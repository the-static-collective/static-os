// Fixed operators over plain text. Imported recipes are data, never programs.
const opNames = {
  trim:'Trim edges', nonblank:'Drop blanks', basename:'File name', stem:'Strip extension',
  lower:'Lowercase', upper:'Uppercase', unique:'Remove duplicates', sort:'Sort',
  reverse:'Reverse', audio:'Audio only', underscores:'Spaces to underscores'
};
const names = Object.keys(opNames);
const bytes = s => new TextEncoder().encode(s).length;
const lowerASCII = s => s.replace(/[A-Z]/g, ch=>ch.toLowerCase());
function step(rows, op) {
  switch (op) {
    case 'trim': return rows.map(s=>s.replace(/^[ \t]+|[ \t]+$/g,''));
    case 'nonblank': return rows.filter(s=>/[^ \t]/.test(s));
    case 'basename': return rows.map(s=>s.split(/[\\/]/).pop());
    case 'stem': return rows.map(s=>{
      const dot=s.lastIndexOf('.');
      return dot>Math.max(0,s.lastIndexOf('/')+1,s.lastIndexOf('\\')+1) ? s.slice(0,dot) : s;
    });
    case 'lower': return rows.map(lowerASCII);
    case 'upper': return rows.map(s=>s.replace(/[a-z]/g, ch=>ch.toUpperCase()));
    case 'unique': return Array.from(new Set(rows));
    case 'sort': return rows.slice().sort();
    case 'reverse': return rows.slice().reverse();
    case 'audio': return rows.filter(s=>/\.(mp3|wav|flac|ogg|m4a|opus|aac)$/.test(lowerASCII(s)));
    case 'underscores': return rows.map(s=>s.replaceAll(' ','_'));
    default: throw Error('Unknown operation.');
  }
}
function applySteps(text, steps) {
  if(typeof text!=='string'||bytes(text)>65536) throw Error('Use up to 64 KiB of UTF-8 text.');
  if(!Array.isArray(steps)||steps.length<1||steps.length>12||steps.some(k=>!names.includes(k)))
    throw Error('Unrecognized tool steps.');
  const rows=text.replace(/\r\n?/g,'\n').split('\n');
  return steps.reduce(step,rows).join('\n');
}
function checkExamples(tests) {
  if(!Array.isArray(tests)||tests.length!==2||!tests.every(pair=>Array.isArray(pair)&&pair.length===2&&
    pair.every(s=>typeof s==='string'&&bytes(s)<=2048)))
    throw Error('Give two input and output pairs, up to 2 KiB per box.');
  if(tests[0][0]===tests[1][0]||tests.every(([a,b])=>a===b))
    throw Error('Use different inputs and show at least one change.');
}
function checked(t) {
  if(!t||t.schema!=='carpcrater.tool/v2'||Object.keys(t).sort().join()!=='name,schema,steps,tests'||
      typeof t.name!=='string'||!t.name.trim()||bytes(t.name)>128) throw Error('Invalid tool or name.');
  checkExamples(t.tests);
  for(const [x,y] of t.tests) if(applySteps(x,t.steps)!==y) throw Error('Recipe failed replay.');
  return t;
}
function checkShelf(items) {
  if(!Array.isArray(items)||items.length>8) throw Error('Shelf limit is eight tools.');
  if(new Set(items.map(t=>checked(t).name)).size!==items.length) throw Error('Use a unique tool name.');
  return items;
}
function learn(tests, items) {
  checkExamples(tests);
  const blocks=checkShelf(items).map(t=>({title:t.name,steps:t.steps,kept:true}))
    .concat(names.map(n=>({title:opNames[n],steps:[n],kept:false})));
  const [[x,y],[probe,answer]]=tests;
  let frontier=[{steps:[],path:[],rows:x.replace(/\r\n?/g,'\n').split('\n')}], tried=0, fitted=0;
  for(let depth=1;depth<=3;depth++){
    const next=[], seen=new Set(), winners=[];
    for(const p of frontier) for(const op of blocks){
      const steps=p.steps.concat(op.steps), key=steps.join('/');
      if(steps.length>12||seen.has(key))continue;
      seen.add(key); tried++;
      const rows=op.steps.reduce(step,p.rows),path=p.path.concat(op);
      if(rows.join('\n')===y){
        fitted++;
        if(applySteps(probe,steps)===answer)winners.push({path,steps});
      }
      if(depth<3) next.push({rows,path,steps});
    }
    if(winners.length) return {tried,fitted,winners};
    frontier=next;
  }
  return {tried,fitted,winners:[]};
}
const demo=JSON.parse(dec('@DEMO@')), runtime=dec('@RUNTIME@');
let shelf=checkShelf(JSON.parse(dec('@SHELF@'))), candidate=null, results=null;
let lesson={name:demo.name,tests:clone(demo.tests)}, trial='humkin/Velvet Sky.ogg\nartwork.jpg\nsets/Carp Radio.mp3';
const route = steps=>steps.map(k=>opNames[k]).join(' → ');
function seedHTML(start,items){
  return dec(template).replace('@TEM'+'PLATE@',template)
    .replace('@SE'+'ED@',enc(JSON.stringify(start)))
    .replace('@SH'+'ELF@',enc(JSON.stringify(checkShelf(items))));
}
function toolPython(tool){
  return runtime.replace('__TOOL__',enc(JSON.stringify(checked(tool))));
}
// Reuse the diagnostic planner to distinguish programs that fit both examples.
function contrast(routes) {
  if(routes.length<2||routes.length>32)return null;
  const questions=[], hypotheses=routes.map((_,i)=>({id:'r'+i,predictions:{}}));
  for(const input of ['B\nA\nC','mix/.wav\nA.ogg\nD.AAC',' a \nA\n a ', 'v.1/Track 01.mp3\nB.png\nC.flac', 'b\nA\nb\n\na']){
    const outputs=routes.map(w=>applySteps(input,w.steps));
    for(const answer of new Set(outputs)){
      if(questions.length===32)break;
      const id='q'+questions.length;
      questions.push({id,input,answer,cost:0,risk:0});
      outputs.forEach((value,i)=>hypotheses[i].predictions[id]=value===answer?'yes':'no');
    }
  }
  const plan=analyze({hypotheses,tests:questions,reports:[]});
  return questions.find(q=>q.id===plan.next)||null;
}
function distinction(){
  const q=results.probe;
  if(!q)return '';
  return '<section class="box">'+tag('MOTIF / A check that separates the rules')+
    '<p class="note">Should this input give the result shown? Your choice filters this preview. The saved tool keeps its two original examples.</p>'+
    '<div class="pair"><label>Input<textarea readonly>'+esc(q.input)+'</textarea></label>'+
    '<label>Proposed result<textarea readonly>'+esc(q.answer)+'</textarea></label></div>'+
    '<div class="row">'+button('acceptProbe','Yes','primary')+button('rejectProbe','No')+'</div></section>';
}

const checksSchema='carpcrater.checks/v1';
const checkText=(s, limit)=>typeof s==='string'&&!/[\uD800-\uDFFF]/u.test(s)&&bytes(s)<=limit;
let pinned=[], expectedDraft='';
function checkedSuite(suite) {
  if(!suite||Object.keys(suite).sort().join()!=='cases,schema'||suite.schema!==checksSchema||
     !Array.isArray(suite.cases)||suite.cases.length<1||suite.cases.length>8)
    throw Error('Open a CarpCrater file with one to eight regression checks.');
  const labels=new Set();
  for(const c of suite.cases){
    if(!c||Object.keys(c).sort().join()!=='expected,input,label'||
       !checkText(c.label,128)||!c.label.trim()||!checkText(c.input,2048)||!checkText(c.expected,2048))
      throw Error('Use named checks with up to 2 KiB per text box.');
    if(labels.has(c.label))throw Error('Use distinct check names.');
    labels.add(c.label);
  }
  return suite.cases;
}
function replay(tool,cases) {
  return cases.map(c=>{
    const actual=applySteps(c.input,tool.steps);
    return {...c,actual,passed:actual===c.expected};
  });
}
function checksPanel() {
  const rows=replay(candidate,pinned);
  return '<details id="checks"'+(rows.length?' open':'')+'><summary>Pin a regression check</summary>'+
    '<p class="note">Use the new input above. Enter what should come out, even if the current route gets it wrong. Pinned checks never teach the search. Save them separately to test a future recipe.</p>'+
    '<label>Expected trial result<textarea id="trial-expected" spellcheck="false">\n'+esc(expectedDraft)+'</textarea></label>'+
    '<div class="row">'+button('pinCheck','Pin this check','',rows.length===8?'disabled':'')+
    button('openChecks','Open checks')+button('saveChecks','Save checks','',rows.length?'':'disabled')+'</div>'+
    rows.map((c,i)=>'<div class="list"><strong>'+esc(c.label)+': '+(c.passed?'Pass':'Mismatch')+'</strong>'+
      '<label>Input<textarea readonly>\n'+esc(c.input)+'</textarea></label>'+
      (c.passed?'':'<label>Expected<textarea readonly>\n'+esc(c.expected)+'</textarea></label>'+
        '<label>Actual<textarea readonly>\n'+esc(c.actual)+'</textarea></label>')+
      button('dropCheck','Remove check','','data-i="'+i+'"')+'</div>').join('')+
    '</details>';
}
function pinCheck() {
  if(!expectedDraft && !confirm('Should this input produce no text at all?'))return false;
  let n=1;
  while(pinned.some(c=>c.label==='Trial '+n))n++;
  pinned=checkedSuite({schema:checksSchema,cases:pinned.concat([{label:'Trial '+n,input:trial,expected:expectedDraft}])});
  expectedDraft='';
  return true;
}
function resetChecks(){pinned=[];expectedDraft='';}
function refreshChecks(){
  show('tools',false);
  $('checks').open=true;
  $('checks').querySelector('summary').focus();
}

function shelfPage(){
  const out=candidate?applySteps(trial,candidate.steps):'';
  const blocked=candidate&&replay(candidate,pinned).some(c=>!c.passed);
  const field=(i,j,title)=>'<label>'+title+'<textarea data-example="'+i+j+'" spellcheck="false">'+esc(lesson.tests[i][j])+'</textarea></label>';
  return '<div id="intro">'+tag('Living Ark  /  Tool workshop')+
    '<h1>Teach a tool by example</h1><p>Show one change and give a second example to test it. Start with the Humkin playlist or use your own text.</p></div>'+
    '<div class="grid"><div><section class="box"><div class="between">'+tag('01 / Show the change')+button('demo','Reset example')+'</div>'+
    '<label>Tool name<input id="tool-name" value="'+esc(lesson.name)+'" maxlength="100"></label>'+
    '<div class="pair">'+field(0,0,'Start with')+field(0,1,'I want')+'</div>'+
    tag('02 / Test on different input')+'<div class="pair">'+field(1,0,'Check with')+field(1,1,'Expected result')+'</div>'+
    '<div class="row">'+button('learn','Find a tool','primary')+button('chain','Try a longer job')+'</div>'+
    '<p class="note">Each line counts, including empty lines. Search uses up to three blocks. A saved tool counts as one.</p></section>'+
    (results?'<section id="found" class="probe">'+tag(results.winners.length?'Matched both examples':'No verified match')+
    '<h2>'+(results.winners.length?results.winners.length+' matching route'+(results.winners.length===1?'':'s'):'Keep this gap open')+'</h2><p>'+
    results.tried+' routes checked. '+results.fitted+' fit the first example.</p>'+
    (results.winners.length?'<p class="note">Several rules can fit the same examples. Inspect the order and try new data before keeping one.</p><label>Route<select id="route">'+
      results.winners.map((w,i)=>'<option value="'+i+'" '+(i===results.selected?'selected':'')+'>'+esc(w.path.map(o=>o.title).join(' → '))+'</option>').join('')+
      '</select></label>':'<p class="note">The shelf and built-in steps could not do this within budget. Check whitespace, simplify the task, or teach one part first.</p>')+'</section>':'')+
    (results?distinction():'')+
    (candidate?'<section class="box" id="trial">'+tag('03 / Try it')+'<h2>'+esc(candidate.name)+'</h2><p class="note">'+esc(route(candidate.steps))+'</p>'+
    '<label>New input<textarea id="trial-text">\n'+esc(trial)+'</textarea></label><label>Live result<textarea id="trial-out" readonly>\n'+esc(out)+'</textarea></label>'+
    checksPanel()+
    (blocked?'<p class="note" role="status">A pinned check disagrees. Choose another route or review the check before keeping or exporting this recipe.</p>':'')+
    '<div class="row">'+button('keep','Keep on shelf','primary',blocked||shelf.some(t=>t.name===candidate.name)?'disabled':'')+button('saveText','Save result')+'</div>'+
    '<div class="row" style="margin-top:10px">'+button('toolpy','Python tool','',blocked?'disabled':'')+button('tooljson','Ark recipe','',blocked?'disabled':'')+'</div>'+
    '<p class="note">The recipe and Python file include both teaching examples. Pinned trials go only in the separate checks file. Run the Python tool with --test or pipe in UTF-8 text.</p></section>':'')+'</div>'+
    '<div><section class="box"><div class="between">'+tag('Tool shelf')+'<strong>'+shelf.length+' / 8</strong></div>'+
    (shelf.length?shelf.map((t,i)=>'<div class="list"><h3>'+esc(t.name)+'</h3><p class="note">'+esc(route(t.steps))+'</p><div class="row">'+button('reuse','Use','primary','data-i="'+i+'"')+
    button('drop','Remove','danger','data-i="'+i+'"')+'</div></div>').join(''):'<p class="note">No tools kept yet. Keep a route to make it available in the next search.</p>')+
    '<p class="note">Save a workshop to carry your tools into another session. It includes the examples and starts with the default diagnostic case. You can also open a saved Ark recipe.</p><div class="row">'+button('carry','Save workshop','primary')+button('importTool','Open recipe')+'</div></section>'+
    '<section class="box">'+tag('Available steps')+'<p class="note">'+Object.values(opNames).join(' · ')+'</p><p class="note">Case changes use A–Z. Sort uses UTF-16 order. Audio recognizes MP3, WAV, FLAC, OGG, M4A, Opus and AAC. File names are text only. No files are renamed.</p>'+
    '<details><summary>Build through Static OS</summary><p class="note">Download an Ark recipe. In the Static OS checkout run this command with the recipe path and a new folder.</p><code>python scripts/static-carpcrater.py carp-tool.json MyTool</code><p class="note">Add <code>--checks carp-checks.json</code> to replay pinned checks as well as both examples. Look for verified.json.</p></details></section></div></div>';
}
function choose(index) {
  results.selected=index;
  candidate=checked({schema:'carpcrater.tool/v2',name:lesson.name.trim(),steps:results.winners[index].steps,tests:clone(lesson.tests)});
}
function showTool(tool) {
  candidate=checked(tool); results=null;resetChecks();
  lesson={name:tool.name,tests:clone(tool.tests)};
  show('tools');$('trial').scrollIntoView({block:'start'});
}
function toolAction(a,i) {
  if(a==='learn'){
    results=learn(lesson.tests,shelf);candidate=null;
    results.probe=contrast(results.winners);
    if(results.winners.length)choose(0);
    show('tools');$('found').scrollIntoView({block:'start'});
  }else if(a==='acceptProbe'||a==='rejectProbe'){
    const q=results.probe;
    results.winners=results.winners.filter(w=>(applySteps(q.input,w.steps)===q.answer)===(a==='acceptProbe'));
    results.probe=contrast(results.winners);
    choose(0);
    show('tools');$('found').scrollIntoView({block:'start'});
  }else if(a==='demo'||a==='chain'){
    lesson=a==='demo'?{name:demo.name,tests:clone(demo.tests)}:{
      name:'Playlist keys',
      tests:[['bus/Radio Song.WAV\ncover.png\nLive/Night Owl.mp3','radio_song\nnight_owl'],
             ['tapes/Final Mix.ogg\nreadme.txt\nALT/Garden Hymn.FLAC','final_mix\ngarden_hymn']]};
    candidate=results=null;resetChecks();show('tools');
  }else if(a==='pinCheck'){
    if(pinCheck())refreshChecks();
  }else if(a==='dropCheck'){
    pinned=pinned.filter((_,index)=>index!==i);refreshChecks();
  }else if(a==='openChecks') $('checks-file').click();
  else if(a==='saveChecks') save('carp-checks.json',JSON.stringify({schema:checksSchema,cases:pinned},null,2),'application/json');
  else if(a==='reuse')showTool(shelf[i]);
  else if(a==='keep'){
    shelf=checkShelf(shelf.concat([clone(checked(candidate))]));
    results=null;show('tools');notice('Kept for this session. Save workshop to carry it forward.');
  }else if(a==='drop'){
    if(confirm('Remove this tool from the session shelf?')){shelf.splice(i,1);candidate=results=null;show('tools')}
  }else if(a==='carry') save('CarpCrater-002-shelf.html',seedHTML(samples[0],shelf),'text/html');
  else if(a==='importTool') $('recipe-file').click();
  else if(a==='toolpy') save('carp-tool.py',toolPython(candidate),'text/plain');
  else if(a==='tooljson') save('carp-tool.json',JSON.stringify(checked(candidate),null,2),'application/json');
  else if(a==='saveText') save('result.txt',applySteps(trial,candidate.steps),'text/plain');
}
function toolInput(el){
  if(el.id==='trial-expected'){expectedDraft=el.value;return;}
  if(el.id==='trial-text'){
    try { $('trial-out').value=applySteps(el.value,candidate.steps);trial=el.value;notice() }
    catch(err){el.value=trial;notice(err.message)}
    return;
  }
  if(el.dataset.example){
    const [i,j]=el.dataset.example.split('');
    lesson.tests[i][j]=el.value;
  }else if(el.id==='tool-name')lesson.name=el.value;
  else return;
  results=candidate=null;resetChecks();
  $('found')?.remove();$('trial')?.remove();
}
$('recipe-file').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';
  if(!file)return;
  try{
    if(file.size>100000)throw Error('Use a recipe up to 100 KB.');
    showTool(JSON.parse(await file.text()));
  }catch(error){notice(error.message)}
};
$('checks-file').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';
  if(!file)return;
  const reviewedCandidate=candidate;
  try{
    if(file.size>100000)throw Error('Use a checks file up to 100 KB.');
    const cases=checkedSuite(JSON.parse(await file.text()));
    if(!candidate||candidate!==reviewedCandidate)throw Error('Choose a route again before opening checks.');
    pinned=cases;expectedDraft='';refreshChecks();
  }catch(error){notice(error.message)}
};
$('view').addEventListener('change',e=>{
  if(e.target.id==='route'){choose(Number(e.target.value));show('tools',false)}
});


function osPlan(architecture,purpose,memory) {
  if(architecture!=='x86_64')throw Error('The boot test currently covers x86-64 only. You can still use the browser tools here.');
  if(!['humkin','library'].includes(purpose)||![512,768].includes(memory))
    throw Error('Choose a supported tool and RAM budget.');
  return {schema:'static-os.plan/3',architecture,purpose,memory_mib:memory};
}
function osPage(){
  return '<div id="intro">'+tag('Static OS / Resurrection 003')+
    '<h1>Build a tiny Linux workshop</h1><p>Choose what it does at startup. Both versions carry the compiler and source needed to build each other.</p></div>'+
    '<div class="grid"><section class="box">'+tag('01 / Choose the guest')+
    '<label>Purpose<select id="purpose"><option value="humkin">Humkin · Extract audio titles</option><option value="library">Library · Find repeated file names</option></select></label>'+
    '<label>Target processor<select id="arch"><option value="x86_64">x86-64 Linux</option><option value="arm64">ARM64 · pending</option></select></label>'+
    '<label>Guest RAM<select id="ram"><option value="768">768 MiB</option><option value="512">512 MiB</option></select></label>'+
    '<div id="plan-preview" class="note"></div>'+button('plan','Save OS plan','primary')+
    '<p class="note">The JSON plan contains these three choices. It never starts a build or a VM by itself.</p></section>'+
    '<section class="box">'+tag('02 / Build on Linux')+
    '<p class="note">In the Static OS checkout, put the plan alongside the prepared seed directory. Run this in a terminal with Python 3.</p>'+
    '<code>python3 scripts/static-resurrection.py realize seed static-os.json MyOS</code>'+
    '<p class="note">This writes a new startup image and a build receipt. Start the guest separately using QEMU and the kernel in your seed.</p>'+
    '<code id="boot-command"></code><p class="note">To test both generations, use a fresh proof folder.</p>'+
    '<code>python3 scripts/static-resurrection.py prove seed proof</code>'+
    '<p class="note">Browser tools work offline on their own. Building Linux needs the source checkout and prepared compiler files. The guest is a text console.</p></section></div>';
}
function refreshPlan(){
  const el=$('plan-preview'), ram=Number($('ram').value);
  const b=document.querySelector('[data-act="plan"]');
  try{
    const data=osPlan($('arch').value,$('purpose').value,ram);
    el.textContent=data.purpose==='humkin'?'Album/Moon Tune.flac → Moon Tune':'book.txt|note.md|book.txt → book.txt';
    $('boot-command').textContent='python3 scripts/static-resurrection.py run seed MyOS/root.cpio --ram '+ram;
    b.disabled=false;
  }catch(err){b.disabled=true;el.textContent=err.message;$('boot-command').textContent='No boot command for this target.'}
}
