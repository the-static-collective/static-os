'use strict';
const $=i=>document.getElementById(i),engine=window.CarpEngine;
const key=location.hash.slice(1)||sessionStorage.getItem('workshop-session')||'';
if(location.hash){sessionStorage.setItem('workshop-session',key);history.replaceState(null,'',location.pathname);}
async function api(op,args={}){const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Workshop-Key':key},body:JSON.stringify({op,args})});const d=await r.json();if(!r.ok)throw Error(d.error||'Local request failed');return d}
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const add=(p,t,x,c)=>{let n=el(t,x,c);p.append(n);return n};
function button(p,label,fn,primary=false){let b=add(p,'button',label,primary?'primary':'');b.type='button';b.onclick=async()=>{try{await fn()}catch(e){notice(e.message,true)}};return b}
function field(p,label,value='',id='',rows=4){let l=add(p,'label',label),t=add(p,'textarea');t.id=id;t.rows=rows;t.value=value;if(id)l.htmlFor=id;return t}
const stage=$('stage');let goal='',tests=[['',''],['','']],routes=[],selected=null,holdout=null,receipt=null,shelf=[],known=null,revision=false,preference='example-first',usedProbes=new Set(),freshInput='',freshExpected='';
const demo={
 'Make song titles from a filename list':{tests:[['album/Aurora.wav\ncover.jpg\nalbum/Blue.flac','Aurora\nBlue'],['album/Canopy.ogg\nalbum/Drift.mp3\nnotes.txt','Canopy\nDrift']],fresh:['set\\Zebra.wav\ncover.png\nset\\Amber.FLAC\nset\\Zebra.wav\nset\\Moon.ogg','Zebra\nAmber\nZebra\nMoon']},
 'Make lowercase song titles from filenames':{tests:[['album/AURORA.WAV\ncover.jpg\nalbum/Blue.flac','aurora\nblue'],['album/Canopy.ogg\nalbum/DRIFT.MP3\nnotes.txt','canopy\ndrift']],fresh:['X/LAST.WAV\ncover.png\nZ/NEW.ogg','last\nnew']},
 'Clean up my playlist list':{tests:[['bus/Radio Song.WAV\ncover.png\nLive/Night Owl.mp3','Radio Song.WAV\nNight Owl.mp3'],['sets/Garden.ogg\nnotes.txt\nOld/Daybreak.FLAC','Garden.ogg\nDaybreak.FLAC']],fresh:['Music/Long Way.mp3\nIMG.jpg\nGarden.wav','Long Way.mp3\nGarden.wav']},
 'Remove repeated entries in a list':{tests:[['Tonn\nAVM\nTonn','Tonn\nAVM'],['pear\napple\npear\npear','pear\napple']],fresh:['b\na\nb\nc\na','b\na\nc']},
 'Put a list in alphabetical order':{tests:[['pear\napple\nbread','apple\nbread\npear'],['c\na\nb','a\nb\nc']],fresh:['z\na\nm','a\nm\nz']}
};
let sample=null,questionPace='balanced',probeDecision=null;
const concepts=[['A goal comes first','You tell the workshop what would help. If it cannot identify your meaning, it asks for examples instead of guessing.'],['Input → output','An example is what goes in and what you expect to come out. Two distinct examples help a computer find a possible rule.'],['A rule is a recipe','A program is a sequence of small steps. Several recipes may match the same examples. You decide which behavior you meant.'],['A fresh check','A new example is a test, not another training example. A different implementation checks whether your rule actually delivers the result.'],['Remember what worked','A verified recipe and your wording form a reusable lesson. The next time you use that phrase, the workshop can bring it back without another cloud request.']];
function notice(s='',error=false){$('notice').textContent=s;$('notice').classList.toggle('warn',error)}
function show(n){stage.replaceChildren();notice();[...$('trail').children].forEach((x,i)=>x.classList.toggle('active',i===n));$('conceptTitle').textContent=concepts[n][0];$('concept').textContent=preference==='less-technical'?concepts[n][1].split('. ')[0]+'.':concepts[n][1]}
async function memory(q=''){const [d,dialogue]=await Promise.all([api('school_state',{goal:q}),api('dialogue_state',{goal:q})]);questionPace=dialogue.pace;shelf=d.shelf;known=d.lesson;preference=d.preference;$('style').value=d.preference;$('memoryLine').textContent=d.history_count+' confirmed lesson version(s) · '+d.feedback_count+' teaching preference(s).';$('status').textContent='Local classroom ready · '+d.style_text;return d}
function download(name,content,type='application/json'){let a=el('a');a.href=URL.createObjectURL(new Blob([content],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
function start(){show(0);add(stage,'h2','What would make your day easier?');add(stage,'p','Use your own words. You don’t need to know what language or program would do it.');let inp=field(stage,'I want to…',goal,'goal',3);button(stage,'Begin with my goal',async()=>{goal=inp.value.trim();if(!goal){notice('Tell me one small thing you would like the computer to do.',true);return}sample=null;tests=[['',''],['','']];freshInput=freshExpected='';selected=null;revision=false;usedProbes.clear();const d=await memory(goal);if(d.lesson)remembered(d.lesson);else examples()},true);
 add(stage,'p','Or try a small real-world exercise:','quiet');
 for(const [name,task] of Object.entries(demo))button(stage,name,async()=>{goal=name;sample=task;tests=JSON.parse(JSON.stringify(task.tests));freshInput=freshExpected='';revision=false;selected=null;usedProbes.clear();const d=await memory(goal);if(d.lesson)remembered(d.lesson);else examples()});
}
function remembered(r){show(0);add(stage,'h2','I remember this lesson.');add(stage,'p','You already taught me what “'+goal+'” meant. Its original examples and fresh check have been replayed.');add(stage,'p',describe(r.tool.steps));button(stage,'Use it on new text',()=>{tests=r.tool.tests;selected=r.tool;revision=true;freshInput='';freshExpected='';trial()},true);button(stage,'Teach a correction instead',()=>{tests=JSON.parse(JSON.stringify(r.tool.tests));revision=true;selected=null;examples()});button(stage,'Share this skill',()=>exportSkill(goal));button(stage,'Different goal',start)}
function describe(steps){return steps.map(s=>engine.opNames[s]).join(' → ')}
function examples(part=0){show(1);add(stage,'h2',preference==='one-step'?(part===0?'Show me the first change.':'Now give me a different example.'):'Show me the change.');add(stage,'p',sample?'These are practice examples, not your own files. Edit any box to teach a different result.':preference==='less-technical'?'Paste a small list on the left. Show what you want it to look like on the right.':'I don’t know the exact rule yet. Paste a little pretend text on the left and what you wish it looked like on the right. If the task requires something beyond text lists, keep that as a new question in the full workshop.');
 const one=preference==='one-step',indices=one?[part]:[0,1],fields=[];for(let i of indices){add(stage,'h3',i===0?'Example 1 · show the change':'Example 2 · another input');let p=add(stage,'div',undefined,'pair'),l=add(p,'div'),r=add(p,'div');fields.push([field(l,'Start with',tests[i][0],'before'+i),field(r,'I want',tests[i][1],'after'+i)]);}
 const capture=()=>indices.forEach((i,j)=>tests[i]=fields[j].map(t=>t.value));
 if(one&&part===0)button(stage,'Next example',()=>{capture();examples(1)},true);
 else button(stage,'Find a possible rule',async()=>{capture();selected=null;usedProbes.clear();const result=engine.learn(tests,shelf);routes=result.winners;await rules(result.tried,result.fitted)},true);
 button(stage,'Back',()=>{capture();if(one&&part===1)examples(0);else start()});
}
async function rules(tried=null,fitted=null){show(2);add(stage,'h2',routes.length?'Here is what I understood.':'I couldn’t find a matching rule.');if(!routes.length){add(stage,'p','The current classroom only combines a small set of text-list operations. This result is not a failure on your part. Make a simpler example, or explore a source in the full workshop.');button(stage,'Change the examples',examples,true);const a=add(stage,'a','Open full workshop');a.href='/advanced';return}
 add(stage,'p',routes.length+' recipe(s) fit your two examples. '+(tried!==null?tried+' routes were tried. ':'')+'Pick what you meant, or let me ask a question that separates them.');
 if(routes.length>1){const decisionLine=add(stage,'p','Checking whether a question would help…','quiet');let choices=await selectProbe();if(!stage.contains(decisionLine))return;probeDecision=choices;if(choices?.q){decisionLine.textContent='One short question can separate these possible rules.';button(stage,'Help me choose',askProbe,true)}else{decisionLine.textContent=choices?.why||'No optional question is worth its current cost. Choose a rule or revise your examples.'}if(choices?.receipt){let d=add(stage,'details');add(d,'summary','Why ask or stop?');add(d,'p','Native MOTIF compared information gain with your stated question cost. This is a relative preference, not a measurement of time or money.');add(d,'pre',JSON.stringify({result:choices.receipt.result,ranked:choices.receipt.ranked_probes.slice(0,3)},null,2))}}
 for(let i=0;i<Math.min(routes.length,18);i++){const r=routes[i],box=add(stage,'div',undefined,'route');add(box,'strong',describe(r.steps));if(r.path.some(p=>p.kept))add(box,'p','Reuses a lesson you kept earlier.','quiet');button(box,'Try this rule',()=>{selected={schema:'carpcrater.tool/v2',name:goal.slice(0,100),steps:r.steps,tests};engine.checked(selected);trial()},routes.length===1)}
 if(routes.length>18)add(stage,'p','Showing the first 18; Help me choose can distinguish more candidates.','quiet');button(stage,'Change examples',examples);
}
async function selectProbe(){
 if(routes.length<2||routes.length>32)return {why:'Too many candidates for one bounded question; choose a rule or refine the examples.'};
 const cases=[],hyp=routes.map((r,i)=>({id:'rule-'+i,predictions:{}}));let id=0;
 for(const x of ['B\nA\nC','mix/.wav\nA.ogg\nD.AAC',' a \nA\n a ','v.1/Track 01.mp3\nB.png\nC.flac','b\nA\nb\n\na']){if(tests.some(t=>t[0]===x)||usedProbes.has(x))continue;let outputs=routes.map(r=>engine.applySteps(x,r.steps));for(const y of new Set(outputs)){if(cases.length===32)break;if(outputs.every(v=>v===y))continue;const q='q'+id++;cases.push({id:q,cost:questionPace==='none'?1.01:questionPace==='fewer'?0.8:0.15,risk:0,input:x,output:y});outputs.forEach((v,i)=>hyp[i].predictions[q]=v===y?'yes':'no')}}
 if(!cases.length){notice('These rules behave the same on my available probe examples; choose the one that makes most sense, then test fresh text.');return}
 const r=await api('reason',{case:{question:'Which text rule matches the human goal?',goal:'Ask only when discrimination is worth the declared question cost.',hypotheses:hyp,tests:cases.map(({id,cost,risk})=>({id,cost,risk})),reports:[]}});const q=cases.find(x=>x.id===r.receipt.next_probe?.id);return {q,receipt:r.receipt,why:'No optional question is worth its current cost. Choose a rule or revise the examples.'}
}
async function askProbe(){const q=probeDecision?.q;if(!q){notice('No useful distinguishing question.');return}
 show(2);add(stage,'h2','One quick question.');add(stage,'p','If you gave me this text, should it produce the result shown?');let p=add(stage,'div',undefined,'pair'),a=add(p,'div'),b=add(p,'div');add(a,'p','Input','quiet');add(a,'pre',q.input);add(b,'p','Proposed output','quiet');add(b,'pre',q.output);
 for(const [label,yes] of [['Yes, that’s what I mean',true],['No, something different',false]])button(stage,label,()=>{usedProbes.add(q.input);routes=routes.filter(x=>(engine.applySteps(q.input,x.steps)===q.output)===yes);return rules()},yes);
 button(stage,'Not sure; show the rules',()=>rules());
}
function trial(){show(3);receipt=null;holdout=null;add(stage,'h2','Try your new tool.');add(stage,'p','I will '+describe(selected.steps)+'.');add(stage,'p','Use new text we haven’t practiced on. Type what you expect before checking. A mismatch teaches us what the rule still gets wrong.');
 if(sample&&!freshInput&&!freshExpected)button(stage,'Use practice trial',()=>{freshInput=sample.fresh[0];freshExpected=sample.fresh[1];trial()});
 const x=field(stage,'New input',freshInput,'fresh-input'),y=field(stage,'What should come out?',freshExpected,'fresh-expected');
 button(stage,'Check this fresh example',async()=>{freshInput=x.value;freshExpected=y.value;if(usedProbes.has(freshInput)){notice('We already used that example to choose a rule. Try different input for the independent check.',true);return}
 const js=engine.applySteps(freshInput,selected.steps);const d=await api('school_verify',{tool:selected,holdout:{input:freshInput,expected:freshExpected}});if(js!==d.actual){notice('The two runtimes disagreed; no lesson kept.',true);return}holdout={input:freshInput,expected:freshExpected};receipt=d;checked()},true);button(stage,'Choose a different rule',()=>{selected=null;if(routes.length)rules();else examples()});
}
function checked(){show(4);add(stage,'h2',receipt.passed?'You taught me something that works.':'Good catch. This rule is not ready.');add(stage,'p',receipt.passed?'Both teaching examples and the fresh example passed in the independent Python runtime. The browser produced the same output.':'The browser and independent Python check agree on the actual result, but it is not what you wanted. Nothing is admitted to the shelf.');let p=add(stage,'div',undefined,'pair'),a=add(p,'div'),b=add(p,'div');add(a,'p','You expected','quiet');add(a,'pre',holdout.expected);add(b,'p','Actual result','quiet');add(b,'pre',receipt.actual);
 if(receipt.passed){button(stage,revision?'Keep this as a revision':'Keep this lesson',async()=>{const d=await api('school_save',{goal,tool:selected,holdout,confirmed:true,revision});await memory(goal);notice(d.status==='kept'?'Saved locally. The next time you use this exact wording, I will remember the verified recipe.':'This exact lesson is already saved.');button(stage,'Share this skill',()=>exportSkill(goal));button(stage,'Open another lesson',()=>{goal='';sample=null;start()},true)},true);button(stage,'Download the tool recipe',()=>download('carp-tool.json',JSON.stringify(selected,null,2)));button(stage,'Download standalone Python tool',async()=>{const d=await api('school_python',{tool:selected,holdout});download('carp-tool.py',d.source,'text/plain')});button(stage,'Download result',()=>download('result.txt',receipt.actual,'text/plain'))}
 else button(stage,'Revise my examples',examples,true);
 button(stage,'Try another fresh example',trial);button(stage,'Back to goal',start);
}
// Apprentice Forge: exact one-skill exchange, no arbitrary code or whole-book import.
function specimen(parent,label,input,expected){add(parent,'h3',label);const row=add(parent,'div',undefined,'pair'),a=add(row,'div'),b=add(row,'div');add(a,'p','Input','quiet');add(a,'pre',input);add(b,'p','Expected output','quiet');add(b,'pre',expected)}
function explainCapsule(parent,c){
 const b=c.body;
 add(parent,'h3',b.goal);add(parent,'p',describe(b.tool.steps));
 for(let i=0;i<2;i++)specimen(parent,'Teaching example '+(i+1),...b.tool.tests[i]);
 specimen(parent,'Independent check',b.independent_check.input,b.independent_check.expected);
 const d=add(parent,'details');add(d,'summary','Exact contents and checksum');add(d,'pre',JSON.stringify(c,null,2));
}
async function exportSkill(g){
 show(4);add(stage,'h2','Pack one skill.');add(stage,'p','This file will contain the wording, the recipe, two teaching examples and the fresh check below. Review them for private information. It does not include your notebook, preferences, other lessons, files or archive.');
 const c=await api('cartridge_export',{goal:g});explainCapsule(stage,c);
 button(stage,'Download this single skill',()=>{download('apprentice-skill.carp.json',JSON.stringify(c,null,2));notice('Cartridge saved. You decide where to send it.')},true);
 button(stage,'Back to skill exchange',exchange);
}
async function exchange(){
 show(0);add(stage,'h2','Pass a skill on.');add(stage,'p','Give another Workshop one working recipe, not your entire memory. It will check the examples before it can keep it.');
 add(stage,'h3','Receive a skill');add(stage,'p','Choose a .carp.json file from someone you trust. It stays on this computer. No programs are run from the file.');
 const f=add(stage,'input');f.type='file';f.id='cartridge-file';f.accept='.json,application/json';
 button(stage,'Review skill file',async()=>{const file=f.files[0];if(!file||file.size>48000)throw Error('Choose one skill file under 48 KB.');const c=JSON.parse(await file.text());await reviewSkill(c)},true);
 button(stage,'Try a practice cartridge',async()=>{const d=await api('cartridge_practice');await reviewSkill(d.cartridge,d.trial)});
 add(stage,'h3','Share a skill you kept');const list=await api('cartridge_catalog');
 if(!list.length)add(stage,'p','No confirmed skills yet. Teach a lesson first.','quiet');
 for(const r of list)button(stage,'Share: '+r.goal,()=>exportSkill(r.goal));
 button(stage,'Back to school',start)
}
async function reviewSkill(c,practice=null){
 const p=await api('cartridge_preview',{cartridge:c});
 engine.checked(p.tool);
 if(engine.applySteps(p.independent_check.input,p.tool.steps)!==p.independent_check.expected)throw Error('Browser and Python replay disagree.');
 show(3);add(stage,'h2','This skill passed its replay.');add(stage,'p','Both teaching examples and the sender’s independent check passed here, in JavaScript and Python. A checksum detects changes, not who sent the file. Nothing has been learned yet.');
 explainCapsule(stage,c);
 if(p.existing==='conflict'){add(stage,'p','You already have a different lesson for these words. It will not be replaced.','warn');button(stage,'Back to skill exchange',exchange);return;}
 if(p.existing==='same'){add(stage,'p','This exact skill is already on your shelf.','quiet');button(stage,'Back to skill exchange',exchange);return;}
 add(stage,'h3','Give it your own fresh check.');add(stage,'p',practice?'This practice example is prefilled. Notice that order and repeated titles must survive. You can change either box.':'Use different input from all three examples above. What do you think should come out?');
 const x=field(stage,'Your new input',practice?.input||'','receiver-input'),y=field(stage,'Your expected result',practice?.expected||'','receiver-expected');
 const results=add(stage,'div');
 button(stage,'Try my check',async()=>{
  results.replaceChildren();const trial={input:x.value,expected:y.value};const r=await api('cartridge_check',{cartridge:c,trial});
  if(engine.applySteps(trial.input,p.tool.steps)!==r.actual)throw Error('The two runtimes disagree.');
  if(x.value!==trial.input||y.value!==trial.expected)return;
  add(results,'p',r.passed?'Your new check passed in both runtimes.':'Your check disagrees. Nothing has been kept.',r.passed?'status':'warn');specimen(results,'What the tool actually returned',trial.input,r.actual);
  if(r.passed)button(results,'Keep this skill in my Workshop',async()=>{
   if(x.value!==trial.input||y.value!==trial.expected)throw Error('Check your edited example again.');
   const saved=await api('cartridge_keep',{cartridge:c,trial,review_sha256:r.review_sha256,confirmed:true});await memory(p.goal);show(4);
   add(stage,'h2','Your shelf just grew.');add(stage,'p',saved.status==='kept'?'This rule is now a building block for future lessons. The original and your fresh check are kept locally.':'This exact lesson was already kept.');
   button(stage,'Use this skill',()=>{goal=p.goal;sample=null;remembered(known)},true);button(stage,'Teach a new task',()=>{goal='';sample=null;start()});button(stage,'Back to skill exchange',exchange);
  },true)
 },true);
 for(const input of [x,y])input.addEventListener('input',()=>results.replaceChildren());
 button(stage,'Do not keep; go back',exchange)
}
$('exchangeSkills').onclick=()=>exchange().catch(e=>notice(e.message,true));
$('exportBook').onclick=async()=>{try{download('school-notebook.json',JSON.stringify(await api('school_export'),null,2));$('feedbackStatus').textContent='Notebook saved. Keep it private.'}catch(e){$('feedbackStatus').textContent=e.message}};
$('saveFeedback').onclick=async()=>{try{const r=await api('school_feedback',{style:$('style').value,helpful:$('helpful').value,confirmed:true});await memory(goal);$('feedbackStatus').textContent='Remembered: '+r.style}catch(e){$('feedbackStatus').textContent=e.message}};
memory().then(async()=>{const p=sessionStorage.getItem('workshop-prefill');if(p){sessionStorage.removeItem('workshop-prefill');goal=p.trim();const d=await memory(goal);if(d.lesson)remembered(d.lesson);else examples()}else start()}).catch(e=>{notice(e.message,true);start()});
