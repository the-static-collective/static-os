'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {buildMemoryProjection}=require('./native/toaster/memory/memory-projection.cjs');
const [dir,output]=process.argv.slice(2);if(!dir||!output)throw Error('memory.cjs INPUT OUTPUT');
const data=JSON.parse(fs.readFileSync(dir,'utf8'));
const featureMap=['three-stills','native-phi-cinematic-cues','native-moving-aperture','native-diffusion-tiny-dream-aperture','selective-editorial-dream'];
const renders=data.screenings.map(r=>{
 if(r.schema!=='static.projector.screening-receipt/v1'||r.witness?.decoded!==true||r.publication!==false||r.witness.sha256!==r.film_sha256)throw Error('Only checked Projector receipts');
 const digest=r.receipt_sha256;
 return {receiptSha256:digest,createdAt:String(r.generation).padStart(3,'0'),receipt:{validation:{accepted:true},treatment:{title:'The Window Remembers',garment:{id:'projector'},toastFeel:{id:'quiet-window'},sections:[{energy:data.audio_energy??0.5}]},render:{visualCompiler:{topology:'three-still-film',operators:[featureMap[r.generation]]}}}};
});
const verified=new Set(renders.map(r=>r.receiptSha256));
const verdicts=data.verdicts.map(v=>{
 if(!verified.has(v.receiptSha256)||!['keep','weird','compost'].includes(v.disposition)||!Number.isInteger(v.rating)||v.rating<1||v.rating>5)throw Error('Verdict held');
 return {schema:'haunted-toaster/human-verdict/v1',verdictId:v.id,createdAt:v.createdAt,renderReceiptSha256:v.receiptSha256,rating:v.rating,disposition:v.disposition,wouldReToast:v.wouldReToast===true};
});
const out={schema:'static.projector.memory-adapter/v1',source:'Exact Toaster buildMemoryProjection; projector screening receipts adapted as feature views, not falsely represented as native Toaster renders',inputOrigins:data.verdicts.map(x=>({id:x.id,origin:x.origin})),projection:buildMemoryProjection({renders,verdicts})};
fs.writeFileSync(output,JSON.stringify(out,null,2)+'\n');
