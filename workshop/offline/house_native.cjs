'use strict';
const fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const expected='35823f8a162b752ffb52b033267199593d84f229ac218e65d4cfc0db91f05f24';
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const [mode,source]=process.argv.slice(2);
(async()=>{
 if(digest(fs.readFileSync(source))!==expected)throw Error('Recovered exact source mismatch.');
 const lex=require(source);
 const arg=JSON.parse(fs.readFileSync(0,'utf8')||'{}');
 if(mode==='prove'){
  const plan=lex.infer('Find duplicate audio files and count them');
  assert.equal(plan.status,'planned');assert.deepEqual(plan.steps,['inventory','hash','duplicates','count']);
  const rows=[{name:'a.wav',size:3,body:'abc'},{name:'b.wav',size:3,body:'abc'},{name:'c.wav',size:3,body:'xyz'}];
  const result=await lex.execute(plan,rows,[],'files',async x=>digest(x.body));
  assert.deepEqual(result.duplicates,[['a.wav','b.wav']]);assert.equal(result.count,3);
  assert.equal(lex.infer('delete duplicates').status,'clarify');
  return {source_sha256:expected,plan,result,checks:['native plan dependency order','native duplicate result and count','destructive intent held']};
 }
 if(mode==='infer')return lex.infer(arg.intent);
 if(mode==='assemble'){
  // Each SHA is a prior streaming observation of actual local bytes by GHoT.
  // Native lexicon then generates its own inventory and duplicate grouping.
  const rows=arg.rows.map(x=>({name:x.path,size:x.size,sha256:x.sha256}));
  const plan=lex.infer(arg.intent);
  return lex.execute(plan,rows,[],'files',async x=>x.sha256);
 }
 throw Error('Unsupported operation.');
})().then(x=>console.log(JSON.stringify(x))).catch(e=>{console.error(e.message);process.exit(1)});
