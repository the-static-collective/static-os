'use strict';
const fs=require('fs'),crypto=require('crypto'),assert=require('node:assert/strict');
const [mode,source]=process.argv.slice(2),sha=b=>crypto.createHash('sha256').update(b).digest('hex');
(async()=>{
 if(sha(fs.readFileSync(source))!=='35823f8a162b752ffb52b033267199593d84f229ac218e65d4cfc0db91f05f24')throw Error('Recovered source mismatch');
 const native=require(source),arg=JSON.parse(fs.readFileSync(0,'utf8')||'{}');
 if(mode==='prove'){
  const plan=native.infer('Compare folders');
  assert.deepEqual(plan.steps,['inventory','hash','compare']);
  const file=(name,body)=>({name,body,size:Buffer.byteLength(body)});
  const report=await native.execute(plan,[file('same','a'),file('changed','a'),file('extra','x')],[file('same','a'),file('changed','b'),file('missing','m')],'files',async f=>sha(f.body));
  assert.deepEqual(report.comparison,{missingFromPrimary:['missing'],onlyInPrimary:['extra'],changed:['changed'],unchanged:['same']});
  return {plan,comparison:report.comparison,checks:['exact native comparison distinguishes same, changed, missing, extra']};
 }
 if(mode==='compare'){
  const files=rows=>rows.map(r=>({name:r.path,size:r.size,sha256:r.sha256}));
  return native.execute(native.infer(arg.intent),files(arg.primary),files(arg.reference),'files',async f=>f.sha256);
 }
 throw Error('Unsupported native mode');
})().then(r=>console.log(JSON.stringify(r))).catch(e=>{console.error(e.message);process.exit(1)});
