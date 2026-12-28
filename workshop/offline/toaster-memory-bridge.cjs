// Read native Haunted Toaster receipt history, not arbitrary paths advertised in receipts.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),cp=require('node:child_process');
const base=__dirname,pins=JSON.parse(fs.readFileSync(path.join(base,'receipts/shared-memory-pins.json'),'utf8'));
for(const [rel,pin] of Object.entries(pins)){if(!rel.endsWith('.cjs'))continue;const bytes=fs.readFileSync(path.join(base,rel));if(crypto.createHash('sha256').update(bytes).digest('hex')!==pin.sha256)throw Error('Native memory donor changed: '+rel)}
const native=require('./donors/shared-memory/toaster/memory/memory-projection.cjs');
const archive=require('./donors/shared-memory/toaster/memory/receipt-archive.cjs');
const verdict=require('./donors/shared-memory/toaster/memory/human-verdict.cjs');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex'),req=(ok,msg)=>{if(!ok)throw Error(msg)};
const HEX=/^[0-9a-f]{64}$/,ID=/^[A-Za-z0-9._-]{1,128}$/;
function safe(root,target,dir=false){
 const rel=path.relative(root,target);req(rel&&!rel.startsWith('..'+path.sep)&&rel!=='..'&&!path.isAbsolute(rel),'Outside selected root');
 let p=root;
 for(const part of rel.split(path.sep)){p=path.join(p,part);const s=fs.lstatSync(p);req(!s.isSymbolicLink(),'Linked memory path held')}
 const s=fs.lstatSync(target);req(dir?s.isDirectory():s.isFile(),'Not a regular local memory object');req(fs.realpathSync(target)===target,'Real path differs');return s;
}
function scan(root){
 req(path.isAbsolute(root),'Choose absolute Toaster root');root=path.resolve(root);req(fs.realpathSync(root)===root&&!fs.lstatSync(root).isSymbolicLink(),'Select direct native Toaster root (not a linked path)');
 const rb=path.join(root,'Receipts','render'),vb=path.join(root,'Receipts','verdict');safe(root,rb,true);
 let budget=0,held=0,renderSeen=0,verdictSeen=0;const reasons=[];
 function read(p){const s=safe(root,p);req(s.size<=4*1024*1024,'Individual memory object exceeds 4 MiB');budget+=s.size;req(budget<=64*1024*1024,'64 MiB read budget reached');const data=fs.readFileSync(p),end=fs.lstatSync(p);req(data.length===s.size&&s.size===end.size&&s.mtimeMs===end.mtimeMs&&s.ino===end.ino,'Memory object changed while reading');return data}
 function hold(reason){held++;if(reasons.length<12)reasons.push(String(reason).slice(0,160))}
 const renders=[],verdicts=[];
 const names=fs.readdirSync(rb).sort();req(names.length<=2000,'More than 2,000 render entries: select a smaller native archive.');
 for(const id of names){
  if(!HEX.test(id)){hold('Unexpected render entry name');continue}renderSeen++;
  try{
   const dir=path.join(rb,id);safe(root,dir,true);
   const entry=JSON.parse(read(path.join(dir,'entry.json')));req(entry.schema===archive.ARCHIVE_SCHEMA&&entry.receiptSha256===id,'Native archive entry mismatch');
   const bytes=read(path.join(dir,'receipt.json'));req(hash(bytes)===id,'Native receipt digest mismatch');const receipt=JSON.parse(bytes);
   req(receipt.schema==='full-measure.video-receipt.v1'&&receipt.validation?.accepted===true,'Render not accepted');
   renders.push({receiptSha256:id,createdAt:String(receipt.createdAt||''),receipt});
  }catch(e){hold(e.message)}
 }
 const ids=new Set(renders.map(r=>r.receiptSha256));
 if(fs.existsSync(vb)){
  safe(root,vb,true);const names=fs.readdirSync(vb).sort();req(names.length<=4000,'More than 4,000 verdict entries: archive too large for first adapter.');
  for(const name of names){if(!name.endsWith('.json')){hold('Unexpected verdict entry name');continue}verdictSeen++;
   try{const v=JSON.parse(read(path.join(vb,name)));req(v.schema===verdict.VERDICT_SCHEMA&&ID.test(v.verdictId)&&name===v.verdictId+'.json'&&ids.has(v.renderReceiptSha256),'Verdict missing verified render or native identity');
   req(typeof v.rating==='number'&&verdict.validateRating(v.rating)===v.rating,'Invalid rating');req(v.disposition===null||verdict.DISPOSITIONS.has(v.disposition),'Invalid disposition');req(typeof v.createdAt==='string'&&v.createdAt.length<=64&&!Number.isNaN(Date.parse(v.createdAt)),'Invalid timestamp');
   verdicts.push({schema:v.schema,verdictId:v.verdictId,createdAt:v.createdAt,renderReceiptSha256:v.renderReceiptSha256,rating:v.rating,disposition:v.disposition,wouldReToast:v.wouldReToast===true});
   }catch(e){hold(e.message)}
  }
 }
 req(renders.length>0,'No verified accepted native render receipts in that root.');
 req(held===0,'Native history incomplete: '+held+' held objects. Refusing to publish a misleading archive cut: '+reasons.join('; '));
 const projection=native.buildMemoryProjection({renders,verdicts});
 return {projection,observed:{renderSeen,verdictSeen,held,readBytes:budget},origin:{repo:'the-static-collective/the-haunted-toaster',commit:'3652c2a96b6b287cda316d1c92daadf7c7417eaf',method:'native buildMemoryProjection, receipt bytes rehashed; verdicts refer to checked receipt'}};
}
if(require.main===module){try{const root=process.argv[2];req(root&&process.argv.length===3,'Usage: node toaster-memory-bridge.cjs ABSOLUTE_TOASTER_ROOT');console.log(JSON.stringify(scan(root)))}catch(e){console.error(e.message);process.exitCode=1}}
function publish(root,options={},confirmed=false){
 req(confirmed===true,'Confirm saving native projection to private memory home');
 const d=scan(root),v=d.projection,c=require('./static-memory-client.cjs').client('toaster',options),old=c.head('render-projection');
 return c.put({key:'render-projection',kind:'haunted-toaster/memory-projection/v1',title:'Toaster render memory',summary:v.renderCount+' checked renders, '+d.observed.verdictSeen+' verdicts; native deterministic projection.',payload:d,source:{native_root:path.resolve(root),archive_cut:v.archiveCut,projection_sha256:v.projectionSha256,boundary:'projection only; originals remain native'},visibility:'private',expected_parent:old?old.id:null,confirmed:true});
}
module.exports={scan,publish};
