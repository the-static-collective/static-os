// 038 deterministic developmental rehearsal; no LLM, network, or actual person claims.
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';import crypto from 'node:crypto';import {createRequire} from 'node:module';
const ROOT=path.dirname(fileURLToPath(import.meta.url)),DONOR=path.join(ROOT,'donors/nursery-038'),require=createRequire(import.meta.url);
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),gitBlob=b=>crypto.createHash('sha1').update(Buffer.concat([Buffer.from('blob '+b.length+'\0'),b])).digest('hex');
const assert=(x,m)=>{if(!x)throw Error(m)};
function verifySources(){
 const pin=fs.readFileSync(path.join(DONOR,'pins.json')),compiled=fs.readFileSync(path.join(DONOR,'compiled-pins.json'));assert(sha(pin)==='433df0a03d932f02ea3d268a8af379aac4d3ead951c4aef29a3fba63be36991d'&&sha(compiled)==='aba4b271491362b7a6d53c8e7ad4da6d15ad71765441dca1d106535b4e408538','Native source manifest changed');
 for(const x of JSON.parse(pin).files){const b=fs.readFileSync(path.join(DONOR,x.path));assert(b.length===x.size&&gitBlob(b)===x.blob,'Source pin mismatch '+x.path)}
 const c=JSON.parse(compiled);assert(c.sourceManifestSha256===sha(pin),'Compiler source binding changed');for(const x of c.files){assert(sha(fs.readFileSync(path.join(DONOR,'compiled',x.dest)))===x.sha256,'Compiled source changed')}
 for(const x of c.runtime)assert(sha(fs.readFileSync(path.join(DONOR,'compiled',x.path)))===x.sha256,'Runtime dependency changed');return c.files.length;
}
verifySources();
const {BandRuntime}=require('./donors/nursery-038/compiled/band/src/runtime.js'),{EventStore}=require('./donors/nursery-038/compiled/band/src/store.js'),{adaptCommittedEventsToStigmergicField}=require('./donors/nursery-038/compiled/band/src/stigmergic-adapter.js'),{reviewGrooveRoom}=require('./donors/nursery-038/compiled/band/src/creative-room-bridge.js');
const {addressFieldTrace,deriveStigmergicField,verifyStigmergicFieldProjection}=await import('./donors/nursery-038/compiled/tranch/src/stigmergic-field.js');
const {addressJson}=await import('./donors/nursery-038/compiled/tranch/src/residual.js'),{encodeMidi}=await import('./donors/nursery-038/phono/src/midi.mjs');
const hash=x=>addressJson(x).hash;
export const PURPOSE='Identify, create, sustain, propagate, and perpetuate the conditions, tools, and relationships for healthy balanced growth.';
const axes=['pulse','space','variation'];
const seeds=[{id:'anchor',label:'Anchor',initial:[50,35,25],role:'bass'},{id:'breathe',label:'Breathe',initial:[30,45,38],role:'guitar'},{id:'spark',label:'Spark',initial:[38,28,46],role:'percussion'}];
const training=[
 [{id:'t1-steady',f:[4,1,1]},{id:'t1-air',f:[1,4,1]},{id:'t1-turn',f:[1,1,4]}],
 [{id:'t2-hold',f:[4,2,0]},{id:'t2-hole',f:[0,4,2]},{id:'t2-swerve',f:[2,0,4]}],
 [{id:'t3-root',f:[4,1,2]},{id:'t3-room',f:[2,4,1]},{id:'t3-leap',f:[1,2,4]}]];
const probes=[
 [{id:'h1-bridge',f:[3,3,1]},{id:'h1-flicker',f:[3,1,3]},{id:'h1-airturn',f:[1,3,3]}],
 [{id:'h2-loop',f:[4,1,0]},{id:'h2-gaps',f:[2,4,1]},{id:'h2-counter',f:[2,1,4]}],
 [{id:'h3-walk',f:[3,2,2]},{id:'h3-rest',f:[1,4,2]},{id:'h3-twist',f:[2,2,4]}],
 [{id:'h4-floor',f:[4,2,1]},{id:'h4-balance',f:[2,3,3]},{id:'h4-accent',f:[1,2,4]}]];
const PLAN={schema:'static-workshop.nursery-plan/v1',purpose:PURPOSE,axes,seeds,training,probes,policy:'fixed seed initial choice; same public synthetic events; own-only vs all-agent trace visibility; no updates until observation cut; additive bounded feature weights; heldout probes predeclared',mix:'first held-out specimen, no post-selection'};
export const PLAN_HASH=hash(PLAN);
const choice=(w,cs)=>cs.map(c=>({id:c.id,score:c.f.reduce((s,v,i)=>s+w[i]*v,0)})).sort((a,b)=>b.score-a.score||a.id.localeCompare(b.id))[0];
const artifact=(c,role='common')=>{
 // Original procedural rhythmic test material, not an existing melody. Feature labels are authored, not inferred by audio recognition.
 const [p,s,v]=c.f,ppq=96,notes=role==='bass'?[43,46,48,41]:role==='guitar'?[67,71,62,65]:role==='percussion'?[36,42,38,46]:[55,59,62,53],ch=role==='percussion'?9:role==='bass'?1:role==='guitar'?2:0;
 const step=s>=4?96:48,offset=v>=3?24:0,events=[];
 for(let i=0;i<8;i++){if(s>=3&&i%3===2)continue;let tick=i*96+((i%2===1)?offset:0);events.push({tick,durationTicks:Math.min(step,72),note:notes[(i+(v>=3?i%3:0))%notes.length],velocity:55+p*9+(i%2)*3,channel:ch})}
 return {schema:'haunted-phonograph/resolved-performance/v1',ppq,tempoBpm:96,events};
};
const allCandidates=new Map([...training.flat(),...probes.flat()].map(x=>[x.id,x]));
function projection(events,visible,cut=events.length){
 const native=adaptCommittedEventsToStigmergicField(events.slice(0,cut));
 const traces=native.traces.filter(t=>visible(t,events[t.sourceSequence-1])).map(addressFieldTrace);
 const p=deriveStigmergicField({schemaVersion:native.schemaVersion,scopeId:native.scopeId,policyVersion:native.policyVersion,adapter:native.adapter,throughSequence:cut,sourceEvents:native.sourceEvents,traces});verifyStigmergicFieldProjection(p);return p;
}
function development(events,cuts,group){
 return seeds.map(seed=>{
  const weights=[...seed.initial],history=[];
  for(const cut of cuts){
   const p=projection(events,(t,e)=>e.type==='clip.proposed'||(e.type==='recognition.recorded'&&(group==='shared'||e.payload.participantId===seed.id))||e.type==='clip.rejected',cut);
   const before=[...weights],delta=[0,0,0],witness=[];
   for(const cell of p.cells){
    if(!['receptivity','return','tension','saturation','inhibition'].includes(cell.channel))continue;
    const c=allCandidates.get(cell.subjectRef);if(!c)continue;
    const sign=['receptivity','return'].includes(cell.channel)?1:-1;
    for(let i=0;i<3;i++)delta[i]+=sign*Math.floor(cell.totalEffectiveMagnitude*c.f[i]/160);
    for(const a of cell.contributions){const e=events[a.sourceSequence-1];witness.push({sourceEvent:e.id,actor:e.payload.participantId||'local-review',subject:cell.subjectRef,channel:cell.channel,magnitude:a.effectiveMagnitude})}
   }
   for(let i=0;i<3;i++)weights[i]=Math.max(1,Math.min(150,weights[i]+delta[i]));
   history.push({cut,field_sha256:p.fingerprint,before,delta,after:[...weights],witness});
  }
  return {id:seed.id,label:seed.label,role:seed.role,purpose:PURPOSE,initial:seed.initial,weights,history,authority:'none'};
 });
}
export function rehearse(){
 const r=new BandRuntime(),sessionId='nursery-038-synthetic',cuts=[];let seq=0;
 const emit=(type,payload)=>{const id='e'+String(++seq).padStart(3,'0');r.dispatch({id,type,sessionId,timestamp:seq,payload});return id};
 emit('session.opened',{sessionId});
 for(const seed of seeds)emit('participant.joined',{participantId:seed.id,role:seed.role});emit('participant.joined',{participantId:'local-fixture',role:'synthetic fixture author'});
 const original={id:'common-control',f:[2,2,2]},originalScore=artifact(original);emit('clip.proposed',{participantId:'local-fixture',clipId:original.id,mediaType:'application/x-original-resolved-score',content:{features:original.f,score_sha256:hash(originalScore)}});emit('clip.admitted',{clipId:original.id});
 for(let k=0;k<training.length;k++){
  const cs=training[k];for(const c of cs)emit('clip.proposed',{participantId:'local-fixture',clipId:c.id,mediaType:'application/x-original-resolved-score',content:{features:c.f,score_sha256:hash(artifact(c)),parent:hash(originalScore)}});
  // Predeclared rotating order avoids permanently giving one seed recency advantage. Fixed independent baseline policies for all encounters.
  for(let j=0;j<seeds.length;j++){const seed=seeds[(j+k)%seeds.length];const picked=choice(seed.initial,cs);emit('recognition.recorded',{participantId:seed.id,targetId:picked.id,outcome:'rings'});}
  cuts.push(r.getStore().getAll().length);
 }
 const trainEvents=r.getStore().getAll();const isolated=development(trainEvents,cuts,'isolated'),shared=development(trainEvents,cuts,'shared');
 // Actual native protected-silence gate specimen, separated from training cuts. No private body in semantic projection.
 const silenceRef='protected-original',sourceHash=hash(originalScore);
 const silence=emit('protected_silence.declared',{silenceId:'silence01',participantId:'anchor',artifactRef:silenceRef,contentHash:sourceHash,causalCutId:trainEvents.at(-1).id});
 const before=hash(r.getSemanticInputs());
 const decision=r.admitArtifactWriteAttempt({id:'attempt-refused',timestamp:++seq,sessionId,actorId:'breathe',actorLocalSequence:1,causalCutId:silence,targetArtifactRef:silenceRef,attemptedEffect:'artifact.write',payloadHash:hash({text:'synthetic refused write'}),payload:{text:'synthetic refused write'}},{ref:'nursery-local-policy',version:'1',inputHash:hash({purpose:PURPOSE}),evaluatorVersion:'1',refusalAudience:['anchor','breathe']});
 assert(decision.disposition==='boundary_refused','Native protected-silence refusal missing');assert(hash(r.getSemanticInputs())===before,'Refused action entered semantic inputs');assert(!r.getStore().serialize().includes('synthetic refused write'),'Refused body leaked');
 const serialized=r.getStore().serialize(),restored=new BandRuntime(EventStore.deserialize(serialized));assert(restored.getStore().serialize()===serialized,'Native Band replay changed');
 const data={schema:'static-workshop.nursery-checkpoint/v1',plan:PLAN,plan_sha256:PLAN_HASH,original_score:originalScore,original_sha256:hash(originalScore),events:JSON.parse(serialized),training_cuts:cuts,isolated,shared,refusal:{disposition:decision.disposition,receipt:decision.receipt.id,semantic_unchanged:true,body_not_retained:true},standing:'synthetic deterministic local specimen; not real personalities'};
 return {...data,checkpoint_sha256:hash(data)};
}
export function resume(checkpoint){
 const {checkpoint_sha256,...body}=checkpoint;assert(hash(body)===checkpoint_sha256,'Dormant checkpoint changed');assert(body.plan_sha256===PLAN_HASH,'Precommitted plan changed');
 const reproduced=rehearse();assert(reproduced.checkpoint_sha256===checkpoint_sha256,'Cold independent rehearsal replay mismatch');
 const restored=EventStore.deserialize(JSON.stringify(body.events));assert(restored.serialize()===JSON.stringify(body.events),'Native cold replay mismatch');
 const comparisons=[];for(const s of seeds){const a=body.isolated.find(x=>x.id===s.id),b=body.shared.find(x=>x.id===s.id);for(let i=0;i<probes.length;i++){const cs=probes[i];const baseline=choice(s.initial,cs),control=choice(a.weights,cs),social=choice(b.weights,cs);comparisons.push({seed:s.id,probe:i+1,baseline:baseline.id,isolated:control.id,shared:social.id,changed:control.id!==social.id,isolated_score:control.score,shared_score:social.score})}}
 const mix=(group,sequence=[1])=>{
  const parts=sequence.flatMap((probe,index)=>seeds.map(s=>{let c=comparisons.find(x=>x.seed===s.id&&x.probe===probe);const id=c[group],score=artifact(allCandidates.get(id),s.role);return {seed:s.id,probe,choice:id,score:{...score,events:score.events.map(e=>({...e,tick:e.tick+index*8*96}))}}}));
  const performance={schema:'haunted-phonograph/resolved-performance/v1',ppq:96,tempoBpm:96,events:parts.flatMap(x=>x.score.events).sort((a,b)=>a.tick-b.tick||a.channel-b.channel||a.note-b.note)};
  const midi=encodeMidi(performance);
  return {parts,performance,sha256:'sha256:'+sha(midi),midi_base64:midi.toString('base64'),parent:body.original_sha256};
 };
 const isolated=mix('isolated'),shared=mix('shared'),suite={standing:'secondary visualization of every held-out specimen in declared order; primary first specimen unchanged if identical',isolated:mix('isolated',[1,2,3,4]),shared:mix('shared',[1,2,3,4])};
 const witness=reviewGrooveRoom({schema:'groove-room/cannon-review/v1',origin:'CANNON_LOCAL_SYNTHETIC',sourceParcelSha256:body.original_sha256,returnParcelSha256:shared.sha256,parentParcelSha256:body.original_sha256,sender:'FICTIONAL_A',recipient:'FICTIONAL_B',rights:'SENDER_ASSERTION_NOT_VERIFIED_LICENSE',semanticEffect:'none',transmitted:false,realParticipants:0,publicationAuthorized:false,decision:'INTERESTING'});
 const out={schema:'static-workshop.nursery-resume/v1',checkpoint_sha256,plan_sha256:PLAN_HASH,comparisons,changed_choices:comparisons.filter(x=>x.changed).length,total_choices:comparisons.length,isolated,shared,suite,encounter_witness:witness,control_ablated_matches:hash(development(body.events.slice(0,body.training_cuts.at(-1)),body.training_cuts,'isolated'))===hash(body.isolated),cold_replay:true,authority:'none',inference_calls:0};
 return {...out,result_sha256:hash(out)};
}
async function main(){
 const op=process.argv[2];if(op==='verify'){console.log(JSON.stringify({compiled:verifySources(),plan_sha256:PLAN_HASH}));return}
 if(op==='rehearse'){console.log(JSON.stringify(rehearse()));return}
 if(op==='resume'){let raw='';for await(const b of process.stdin)raw+=b;assert(raw.length<1000000,'Checkpoint too large');console.log(JSON.stringify(resume(JSON.parse(raw))));return}
 throw Error('Unknown nursery method');
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))main().catch(e=>{console.error(e.message);process.exit(1)});
