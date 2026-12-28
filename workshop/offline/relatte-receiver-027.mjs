// Workshop policy adapter. Native reLATTE protocol/receiver files remain unmodified.
import {createHash,randomUUID} from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
process.umask(0o077);
const base=path.dirname(fileURLToPath(import.meta.url)),donor=path.join(base,'donors','relatte-027');
const hash=b=>createHash('sha256').update(b).digest('hex');
function need(x,s){if(!x)throw Error(s)}
function json(p,limit=2*1024*1024){const s=fs.lstatSync(p);need(s.isFile()&&!s.isSymbolicLink()&&s.size<=limit,'Unsafe/bounded JSON file');return JSON.parse(fs.readFileSync(p,'utf8'))}
const pins=json(path.join(donor,'source-pins.json')),dep=json(path.join(donor,'dependency-pins.json'));
for(const f of [...pins.files,...dep.files,json(path.join(donor,'portable-pin.json'))]){
 const p=path.join(donor,f.path),s=fs.lstatSync(p);need(s.isFile()&&!s.isSymbolicLink()&&s.size===f.bytes&&hash(fs.readFileSync(p))===f.sha256,'Native dependency pin failed: '+f.path);
}
const {LocalReceiver}=await import('./donors/relatte-027/src/receiver.ts');
const {LocalReceiver:PortableReceiver}=await import('./donors/relatte-027/src/receiver-portable.ts');
const {verifyCrossingEnvelope,verifyReceipt}=await import('./donors/relatte-027/src/protocol.ts');
const {canonicalize}=await import('./donors/relatte-027/src/canonical.ts');
const {sealOpaqueOrganCrossing,verifyOpaqueOrganCrossing}=await import('./donors/relatte-027/src/organ.ts');
const equal=(a,b)=>canonicalize(a)===canonicalize(b);
const pub=j=>{need(j&&j.kty==='EC'&&j.crv==='P-256'&&!('d' in j)&&typeof j.x==='string'&&typeof j.y==='string','Invalid public JWK');return {kty:'EC',crv:'P-256',x:j.x,y:j.y}};
const particular=k=>'ghot-p256:'+hash(Buffer.from(canonicalize(pub(k))));
const now=()=>new Date().toISOString();
const world='static-workshop:whole-body-receiver/v1',contract='static-workshop.native-custody/v1';
function rootPath(raw,fresh=false){
 need(typeof raw==='string'&&path.isAbsolute(raw),'Receiver root must be absolute');
 const root=path.resolve(raw);let p=fresh?path.dirname(root):root;
 need(fs.realpathSync(p)===p&&!fs.lstatSync(p).isSymbolicLink(),'Receiver path must be direct, existing local directory; no links');
 if(fresh)need(!fs.existsSync(root),'Receiver root already exists');else need(fs.lstatSync(root).isDirectory(),'Expected receiver directory');
 return root;
}
function enrollment(root){
 const c=json(path.join(root,'receiver.json')),k=json(path.join(root,'receiver-key.json'),16384),mode=json(path.join(root,'workshop-filename-profile.json'),1024).profile;
 need(['native','portable'].includes(mode),'Invalid receiver filename profile');
 const key=pub(k.public_jwk);need(c.schema==='relatte.local-receiver-config/v0'&&c.world_id===world&&c.contract_ref===contract&&typeof c.receiver_particular==='string','Unexpected native receiver configuration');
 return {schema:'static-workshop.native-receiver-enrollment/v1',world_id:world,contract_ref:contract,receiver_particular:c.receiver_particular,public_key:key,audience:particular(key),filename_profile:mode};
}
async function init(raw,profile){
 const root=rootPath(raw,true),mode=profile|| (process.platform==='win32'?'portable':'native');need(['native','portable'].includes(mode),'Unknown filename profile');need(process.platform!=='win32'||mode==='portable','Native colon filename unsupported on Windows; choose portable.');
 const Receiver=mode==='portable'?PortableReceiver:LocalReceiver;
 await Receiver.create(root,{world_id:world,contract_ref:contract,receiver_particular:'local-receiver:'+randomUUID()});
 fs.writeFileSync(path.join(root,'workshop-filename-profile.json'),JSON.stringify({profile:mode}),{flag:'wx',mode:0o600});
 // Native receiver stores a local private JWK. Keep it in the private root only.
 return enrollment(root);
}
function guardNativeRoot(root){
 const p=path.join(root,'journal.jsonl'),s=fs.lstatSync(p);need(s.isFile()&&!s.isSymbolicLink()&&s.size<=512*1024,'Unsafe/oversized receiver journal');
 const folder=path.join(root,'payloads');
 if(fs.existsSync(folder))need(fs.lstatSync(folder).isDirectory()&&!fs.lstatSync(folder).isSymbolicLink()&&fs.realpathSync(folder)===folder,'Unsafe payload folder');
 const lines=fs.readFileSync(p,'utf8').split('\n').filter(Boolean);need(lines.length<=3,'One crossing per isolated receiver root');
 return lines.map(x=>JSON.parse(x));
}
async function open(root,expected){
 const e=enrollment(root);need(equal(e,expected),'Receiver enrollment/key changed');
 const events=guardNativeRoot(root);
 for(const event of events){
  const q=event.receipt;need(q&&equal(pub(q.signing.public_key),e.public_key)&&q.world_id===world&&q.receiver_particular===e.receiver_particular&&q.contract_ref===contract&&await verifyReceipt(q),'Journal receipt not signed by enrolled receiver');
  need(/^relatte-crossing-v0:[a-f0-9]{64}$/.test(event.crossing_id),'Unsafe journal crossing ID');
  if(event.event_type==='CUSTODY'&&q.extensions?.local_receiver?.payload_custody?.retained){
   const f=path.join(root,'payloads',(e.filename_profile==='portable'?event.crossing_id.replace(':','_'):event.crossing_id)+'.bin'),s=fs.lstatSync(f);
   need(s.isFile()&&!s.isSymbolicLink()&&s.size<=65536,'Unsafe custody payload');
  }
 }
 const Receiver=e.filename_profile==='portable'?PortableReceiver:LocalReceiver;return {receiver:await Receiver.open(root),events};
}
async function receive(q){
 const root=rootPath(q.root),e=q.enrollment;need(process.platform!=='win32'||e.filename_profile==='portable','Native colon filename unsupported on Windows; choose portable.');
 const {receiver}=await open(root,e),packet=q.packet,o=packet.offer,crossing=packet.envelope,sender=pub(q.trusted_sender);
 need(packet.schema==='static-workshop.repertoire-crossing/v1'&&o.schema==='static-workshop.repertoire/v1'&&o.type==='offer','Wrong bounded offer profile');
 need(equal(pub(crossing.signing.public_key),sender)&&particular(sender)===crossing.source_particular&&crossing.audience_policy===e.audience&&crossing.extensions.receiver_particular===e.audience&&crossing.requested_effect==='REVIEW_ONLY'&&crossing.extensions.authority==='NONE'&&crossing.extensions.offer_id===o.id,'Pinned sender/audience/authority mismatch');
 need(await verifyCrossingEnvelope(crossing),'Native TypeScript signature verification refused');
 need(typeof q.body_b64==='string'&&q.body_b64.length<=90000,'Payload bound');
 const bytes=Buffer.from(q.body_b64,'base64');need(bytes.length>0&&bytes.length<=65536&&hash(bytes)===o.id&&crossing.payload_refs.length===1&&crossing.payload_refs[0].address==='sha256:'+o.id,'Offer byte digest mismatch');
 const {id,...body}=o;need(equal(JSON.parse(bytes.toString('utf8')),body),'Body differs from reviewed offer');
 const idCross=crossing.crossing_id;const snapshot=receiver.snapshot();need(snapshot.received.length===0||snapshot.received.length===1&&snapshot.received[0]===idCross,'Receiver already belongs to another crossing');
 const received=await receiver.receive(crossing,now());
 const disposition=await receiver.dispose(idCross,'HOLD',now(),{note:'Quarantine source-verified offer for independent Workshop review; no admission.'});
 const custody=await receiver.verifyPayloadBytes(idCross,bytes,now());
 // Cold open the actual native journal and verify retained material before returning.
 const cold=await replay({root,enrollment:e,crossing_id:idCross,offer_id:o.id});
 need(equal(cold.received,received)&&equal(cold.disposition,disposition)&&equal(cold.custody,custody),'Cold replay changed receipt');
 return cold;
}
async function replay(q){
 const root=rootPath(q.root),e=q.enrollment,{receiver,events}=await open(root,e),snap=receiver.snapshot(),id=q.crossing_id;
 need(/^relatte-crossing-v0:[a-f0-9]{64}$/.test(id)&&/^[a-f0-9]{64}$/.test(q.offer_id),'Invalid crossing/material identity');
 need(snap.received.length===1&&snap.received[0]===id&&snap.held.length===1&&snap.held[0]===id&&snap.admitted.length===0&&receiver.journalLength()===3&&events.length===3,'Native custody not complete or changed');
 const received=receiver.getReceiveReceipt(id),disposition=receiver.getDispositionReceipt(id),custody=receiver.getPayloadCustodyReceipt(id);
 need(received.kind==='RECEIVED'&&received.semantic_effect==='none'&&disposition.kind==='R3_HOLD'&&disposition.semantic_effect==='none'&&custody.kind==='PAYLOAD_BYTES_VERIFIED'&&custody.semantic_effect==='none','Native HOLD/custody required');
 const claim=custody.extensions.local_receiver.payload_custody;
 need(claim.sha256===q.offer_id&&claim.retained===true&&claim.disposition==='HOLD'&&claim.receive_receipt_id===received.receipt_id&&claim.disposition_receipt_id===disposition.receipt_id,'Custody proof does not bind offer');
 return {received,disposition,custody,snapshot:snap,journal_events:events.length,native_scope:'RECEIVED + R3_HOLD + PAYLOAD_BYTES_VERIFIED; no semantic admission'};
}
try{
 const q=JSON.parse(fs.readFileSync(0,'utf8'));
 const result=q.action==='init'?await init(q.root,q.filename_profile):q.action==='receive'?await receive(q):q.action==='replay'?await replay(q):null;
 need(result,'Unknown receiver action');console.log(JSON.stringify(result));
}catch(e){console.error(String(e.message||e));process.exitCode=1}
