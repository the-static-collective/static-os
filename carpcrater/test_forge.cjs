// Exercise the bundled engine, including its shelf round trip. No browser required.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
function run(html, test) {
  const seed = html.split('application/octet-stream">')[1].split('<')[0];
  const script = html.split('<script>')[1].split('</script>')[0];
  const nodes = {};
  const document = {
    getElementById(id) {
      return nodes[id] ??= {addEventListener(){},scrollIntoView(){},textContent:id==='seed'?seed:''};
    },querySelectorAll(){return []}, addEventListener(){}
  };
  const fixture = name => JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures',name+'.json'),'utf8'));
  const ctx = {assert,fixture,console,document,TextEncoder,TextDecoder,btoa,atob,scrollTo(){}};
  vm.runInNewContext(script+'\n'+test,ctx,{timeout:15000});
  return ctx;
}
const html = fs.readFileSync(path.join(__dirname,'CarpCrater-002.html'),'utf8');
const learned=run(html,`
  // Two examples match both routes. Independent expectations catch the wrong one.
  const order=checked(fixture('order-recipe'));
  const reverse=checked({...order,steps:['reverse']});
  const suite=checkedSuite(fixture('order-checks'));
  assert.equal(replay(order,suite)[0].passed,true);
  assert.equal(replay(reverse,suite)[0].passed,false);
  assert.throws(()=>checkedSuite({schema:checksSchema,cases:suite.concat(suite)}));
  assert.throws(()=>checkedSuite({schema:checksSchema,cases:suite,steps:['exec']}));
  candidate=reverse;pinned=suite;
  assert.match(shelfPage(),/Mismatch/);
  assert.match(shelfPage(),/data-act="keep" disabled/);
  resetChecks();
  assert.equal(shelf.length,0);
  assert.throws(()=>osPlan('arm64','humkin',768));
  assert.throws(()=>osPlan('x86_64','humkin',128));
  lesson={name:'Order',tests:[['b\\na','a\\nb'],['z\\nx','x\\nz']]};
  toolAction('learn');
  assert.equal(results.winners.length,2);
  assert(results.probe);
  toolAction('acceptProbe');
  assert.equal(results.winners.length,1);
  toolAction('chain');
  toolAction('learn');
  assert.equal(results.winners.length,0);
  console.log('Longer task without shelf:',results.tried,'attempts, no match');
  toolAction('demo');
  toolAction('learn');
  console.log('First task:',results.tried,'attempts',results.winners.map(w=>w.steps));
  assert.equal(candidate.steps.length,3);
  assert.equal(applySteps('cover.jpeg\\nroom/Night.mp3',candidate.steps),'Night');
  toolAction('keep');
  assert.equal(shelf.length,1);
  globalThis.child=seedHTML(samples[0],shelf);
`);
const replay=run(learned.child,`
  assert.equal(shelf.length,1);
  toolAction('chain');
  toolAction('learn');
  console.log('Longer task with shelf:',results.tried,'attempts',results.winners.map(w=>w.steps));
  assert.equal(candidate.steps.length,5);
  assert(results.winners[0].path.some(o=>o.kept));
  assert.equal(applySteps('demo/Track 03.ogg\\nart.png',candidate.steps),'track_03');
  globalThis.recipe=JSON.stringify(candidate);
  globalThis.plan=JSON.stringify(osPlan('x86_64','library',512));
  globalThis.generated=toolPython(candidate);
  assert.throws(()=>checked({...candidate,steps:['exec']}));
  assert.throws(()=>checked({...candidate,tests:[['x','x'],['x','y']]}));
  assert.throws(()=>checkShelf([candidate,candidate]));
  assert.throws(()=>applySteps('x'.repeat(65537),['trim']));
  assert.throws(()=>applySteps('x',Array(13).fill('trim')));
  assert.equal(learn([['a','b'],['c','d']],shelf).winners.length,0);
  assert.equal(learn([['a','A'],['b','wrong']],[]).winners.length,0);
  toolAction('keep');
  globalThis.child=seedHTML(samples[0],shelf);
  globalThis.vectors=names.map(op=>[op,applySteps('  B   a  \\nC:\\\\A\\\\first.ogg\\n.hey\\n音.ogg\\n音.ogg\\n\\n /dir/.env\\n😄\\nZ.txt', [op])]);
`);
run(replay.child,'assert.equal(shelf.length,2); assert.equal(learn(shelf[1].tests,shelf).winners[0].path.length,1)');
if(process.argv[2]){
  for(const [name,content] of [['static-os.json',replay.plan],['recipe.json',replay.recipe],['generated.py',replay.generated],['vectors.json',JSON.stringify(replay.vectors)]])
    fs.writeFileSync(path.join(process.argv[2],name),content,{flag:'wx'});
}
console.log('PASS · search, mismatch, saved shelf, reuse and second generation');
