// Workshop adapter around the exact native CANNON composeCrossings slice.
// It runs no live scout, complete genesis packet, repository writes or field work.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';
process.umask(0o077);
const base=path.dirname(fileURLToPath(import.meta.url)),root=path.join(base,'donors','crossing-028');
const sha=b=>createHash('sha256').update(b).digest('hex');
const need=(x,msg)=>{if(!x)throw Error(msg)};
const pins=JSON.parse(fs.readFileSync(path.join(root,'pins.json'),'utf8'));
for(const p of pins){const f=path.join(root,p.path);const s=fs.lstatSync(f);need(s.isFile()&&!s.isSymbolicLink()&&s.size===p.bytes&&sha(fs.readFileSync(f))===p.sha256,'Pin mismatch: '+p.path);if(p.git_blob){const b=fs.readFileSync(f);need(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')===p.git_blob,'Git blob mismatch: '+p.path)}}
const {composeCrossings,authorizeSimulation,checkCrossing}=await import(pathToFileURL(path.join(root,'cannon/src/constellation/crossings.mjs')).href);
const {printableHtml}=await import(pathToFileURL(path.join(root,'graft/src/work-kit.mjs')).href);
const roots=Object.fromEntries(['planz','jarvis','relatte','fullmeasure','stillhere','graft'].map(k=>[k,path.join(root,k)]));
const scope={mission:'open',localOnly:true,fictionalOnly:true,authorized:true,revoked:false,receiver:'HOLD'};
function gate(input){const v=authorizeSimulation(input);need(v.run===true&&v.status==='ADMIT_LOCAL_SIMULATION_ONLY','Native CANNON gate: '+v.status);return v;}
function crossing(owner,pin,contract,status){return checkCrossing({schema:'constellation.crossing/v1',owner,pin,contract,status,evidence:'SOFTWARE_EXECUTED',fieldVerified:false,physicalActs:0,externalContacts:0,hardwarePower:'UNKNOWN',computeClaim:'LOCAL_PROCESS_ONLY'});}
async function nativeExercise(){
 const approved=gate(scope),r=await composeCrossings(roots);
 need(r.receiver?.cases?.length===3&&r.receiver.cases.every(x=>x.signaturesVerified&&x.counterfeitRefused&&!x.duplicateAppended),'Native receiver controls absent');
 need(r.receiver.cases.find(x=>x.receiverPolicy==='HOLD').storedObservations===0&&r.receiver.cases.find(x=>x.receiverPolicy==='REFUSE').storedObservations===0&&r.receiver.cases.find(x=>x.receiverPolicy==='ADMIT').storedObservations===1,'Native receiver effects mismatch');
 need(r.crossings.length===6&&r.crossings.every(x=>checkCrossing(x))&&r.graftHtml.includes('REVIEW REQUIRED'),'Native coordination incomplete');
 return {schema:'static-workshop.constellation-slice/v1',gate:approved,crossings:r.crossings,plan_return:r.packet,observation:r.observation,plans:r.plans,receiver:r.receiver,practice:r.practice,graft_html:r.graftHtml,html_sha256:sha(r.graftHtml),scope:'Exact native composeCrossings; historical selected donor slice, fictional zero-contact exercise; no complete genesis packet or current live scout.'};
}
function reviewedSheet(q){
 const g=gate(q.authorization);need(q.receipt?.schema==='static-workshop.laboratory/v1'&&q.receipt.type==='experiment-receipt'&&q.receipt.authority==='NONE'&&q.receipt.external_effects===0&&q.receipt.verdict==='SUPPORTS_BOUNDED_EXAMPLE','No supporting bounded experiment');
 need(q.ring?.schema==='motif.cartridge-hypergraph-selection.v1'&&q.ring.all_goals_covered===true&&q.ring.authority==='NONE','Native selection not available');
 const selected=q.receipt.checks.find(x=>x.candidate===q.receipt.selected&&x.result==='SUPPORTS');
 need(selected&&Array.isArray(selected.route)&&selected.route.every(x=>typeof x==='string')&&typeof q.receipt.goal==='string'&&q.receipt.goal.length<=1000,'Review receipt lacks checked route');
 // Native pure renderer receives a truthful offline review plan, following the
 // native CANNON precedent; never invent a live-public-scout.
 const plan={schema:'graft.useful-work-plan/v1',title:'Review this local composition',question:q.receipt.goal,focus:'general',observed_at:q.receipt.observed_at,next_24h:'Locally inspect the checked route '+selected.route.join(' → ')+'. This is a bounded software experiment; any external use or promotion requires a separate review.',original_source_refs:[{title:'MOTIF native RING-003 hypergraph',url:'https://github.com/the-static-collective/MOTIF/blob/9e4fc10c02e09f8e4507ab33994bc2a3115cc3b8/experiments/cartridge-ring-003/hypergraph.py',sha:'9e4fc10c02e09f8e4507ab33994bc2a3115cc3b8'},{title:'CANNON native constellation crossing',url:'https://github.com/the-static-collective/CANNON/blob/beb006e236f099fa5d40c2f01ea0aa9a2126f39a/src/constellation/crossings.mjs',sha:'beb006e236f099fa5d40c2f01ea0aa9a2126f39a'},{title:'GRAFT native printable renderer',url:'https://github.com/the-static-collective/GRAFT/blob/aa3984d2dbdf949996639b029ca0d95ab6c290e5/src/work-kit.mjs',sha:'aa3984d2dbdf949996639b029ca0d95ab6c290e5'}],authority:'none'};
 const html=printableHtml(plan);
 const rows=[crossing('the-static-collective/MOTIF','9e4fc10c02e09f8e4507ab33994bc2a3115cc3b8','motif.cartridge-hypergraph-selection.v1','HOLD'),crossing('the-static-collective/GRAFT','aa3984d2dbdf949996639b029ca0d95ab6c290e5','graft.useful-work-plan/v1','LOCAL_ARTIFACT')];
 return {schema:'static-workshop.composition-review-sheet/v1',gate:g,plan,html,html_sha256:sha(html),crossing_rows:rows,scope:'Local GRAFT review renderer and native CANNON typed crossing checks. No new authority, fresh scout, or canon selection.'};
}
try{const raw=fs.readFileSync(0,'utf8');need(raw.length<=1024*1024,'Request too large');const q=JSON.parse(raw);
 const result=q.action==='native-constellation'?await nativeExercise():q.action==='review-sheet'?reviewedSheet(q):q.action==='gate'?authorizeSimulation(q.authorization):null;
 need(result,'Unknown adapter action');console.log(JSON.stringify(result));
}catch(err){console.error(String(err?.stack||err));process.exitCode=1}
