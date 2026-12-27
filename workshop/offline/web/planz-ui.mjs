import * as P from './planz-engine.mjs';import jubilee from './planz-seed.mjs';
const $=x=>document.getElementById(x);
if(location.hash){sessionStorage.setItem('workshop-session',location.hash.slice(1));history.replaceState(null,'',location.pathname)}
const add=(p,t,txt,cls)=>{const e=document.createElement(t);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;p.append(e);return e};
const notice=(s='')=>$('notice').textContent=s;
function button(p,label,fn){const b=add(p,'button',label);b.type='button';b.onclick=()=>Promise.resolve().then(fn).catch(e=>notice(e.message));return b}
function download(name,v){const a=add(document.body,'a');a.href=URL.createObjectURL(new Blob([JSON.stringify(v,null,2)+'\n'],{type:'application/json'}));a.download=name;a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},1000)}
let seed=jubilee,events=[],goal='BOTH',lastSelection=null;
try{const x=JSON.parse(sessionStorage.getItem('planz-draft')||'null');if(x){P.plan(x.seed,x.events,x.goal);({seed,events,goal}=x)}}catch{notice('Saved tab draft could not be reopened. Starting with the Jubilee seed.')}
function keepTab(){sessionStorage.setItem('planz-draft',JSON.stringify({seed,events,goal}))}
function loadSeed(s,es=[],g=s.goals[0].id){P.plan(s,es,g);seed=s;events=es;goal=g;render()}
function observe(step,decision,note){if(!note.trim())throw Error('Name what happened, or why you are holding.');const es=[...events,{step,decision,note:note.trim(),at:new Date().toISOString()}];P.plan(seed,es,goal);events=es;render()}
async function depart(t){
 const r=P.plan(seed,events,goal);if(!t.pre.every(f=>r.facts.includes(f))||['held','reported'].includes(r.statuses[t.id]))throw Error('This step is not ready.');
 lastSelection=await P.select(seed,t.id,'SELECT_FOR_REVIEW',new Date().toISOString());keepTab();
 sessionStorage.setItem('planz-handoff',JSON.stringify({route:t.route,title:t.title,query:t.query,done:t.done,selection:lastSelection}));
 if(t.route==='school')sessionStorage.setItem('workshop-prefill',t.query);
 if(t.route==='habit')sessionStorage.setItem('settlement-habit-prefill',JSON.stringify({title:t.title,ready:t.done}));
 location.href={desk:'/',research:'/advanced',school:'/school',site:'/site-forge',ground:'/settlement',habit:'/kairos'}[t.route];
}
function render(){
 const r=P.plan(seed,events,goal);keepTab();$('title').textContent=seed.title;$('purpose').textContent=seed.purpose;$('target').replaceChildren();
 for(const g of seed.goals){const o=add($('target'),'option',g.title);o.value=g.id;o.selected=g.id===goal}
 const n=$('next');n.replaceChildren();
 if(r.status==='PLAN_FOUND'){const next=seed.tasks.find(t=>t.id===r.steps[0]);add(n,'span','NEXT USEFUL STEP','eyebrow');add(n,'h3',next.title);add(n,'p','Plan proposes '+r.steps.length+' remaining steps · '+r.cost+' declared effort units · independent order replay passed. These are not estimates of time or actual resources.','quiet');button(n,'Open next step in '+P.ROUTES[next.route],()=>depart(next))}
 else if(r.status==='REVIEW_READY_SELF_REPORTED'){add(n,'h3','Ready for human review');add(n,'p','All selected goal gates are reported. No real-world completion, funding or permission independently verified.')}
 else{add(n,'h3','Held · no supported route');add(n,'p','Revisit a held step or select a different goal. The planner will not invent missing facts.')}
 const box=$('cards');box.replaceChildren();
 for(const t of seed.tasks){const status=r.statuses[t.id]||'pending',ready=t.pre.every(f=>r.facts.includes(f)),c=add(box,'article',undefined,'step '+(r.steps[0]===t.id?'next':status));
 add(c,'span',t.region+' · '+(status==='pending'?(ready?'Ready to investigate':'Waiting on earlier step'):status.replace('-',' ')),'eyebrow');add(c,'h3',t.title);add(c,'p','Check: '+t.done);if(t.due)add(c,'p','Review by '+t.due+' (verify current dates).','quiet');if(t.source){const a=add(c,'a','Source (open if online)');a.href=t.source;a.target='_blank';a.rel='noopener noreferrer'}
 if(!ready)add(c,'p','Prerequisites: '+t.pre.filter(f=>!r.facts.includes(f)).join(', '),'quiet');
 if(r.notes[t.id])add(c,'p','Latest note: '+r.notes[t.id],'quiet');
 const note=add(c,'textarea');note.maxLength=1200;note.placeholder='What happened / what is still missing?';note.setAttribute('aria-label','Observation for '+t.title);
 if(ready&&!['held','reported'].includes(status)){button(c,P.ROUTES[t.route],()=>depart(t));button(c,'Report gate met',()=>observe(t.id,'report',note.value));}
 if(status!=='held')button(c,'Hold',()=>observe(t.id,'hold',note.value));
 if(status!=='pending')button(c,'Reopen / correct',()=>observe(t.id,'reopen',note.value));
 }
 const h=$('history');h.replaceChildren();for(const e of [...events].reverse())add(h,'li',e.at+' · '+e.step+' · '+e.decision+' · '+e.note);notice();
}
$('target').onchange=()=>{goal=$('target').value;render()};
$('save').onclick=async()=>{try{download('planz-private-save.json',await P.pack(seed,events,goal))}catch(e){notice(e.message)}};
$('seed').onclick=()=>{if(!events.length||confirm('Open the original seed? Save first if you want to retain your notes.'))loadSeed(jubilee,[],'BOTH')};
$('load').onclick=async()=>{try{const f=$('file').files[0];if(!f||f.size>512000)throw Error('Choose a plan file under 512 KB.');const x=JSON.parse(await f.text());const p=x.schema==='planz.workshop-save/v1'?await P.unpack(x):{seed:P.validate(x),events:[],goal:x.goals[0].id};const b=$('review');b.replaceChildren();add(b,'p',p.seed.title+' · '+p.events.length+' observations checked. Replace the tab draft?');button(b,'Open reviewed plan',()=>{loadSeed(p.seed,p.events,p.goal);b.replaceChildren()});button(b,'Cancel',()=>b.replaceChildren())}catch(e){notice(e.message)}};
let rows=[];function row(){if(rows.length>=20)throw Error('At most 20 steps.');const b=add($('rows'),'div',undefined,'custom-row'),t=add(add(b,'label','Step title'),'input'),d=add(add(b,'label','How will you know it is ready?'),'input'),r=add(add(b,'label','Workshop tool'),'select');t.maxLength=160;d.maxLength=500;for(const [id,label] of Object.entries(P.ROUTES)){const o=add(r,'option',label);o.value=id}const item={t,d,r,b};rows.push(item);button(b,'Remove step',()=>{rows=rows.filter(x=>x!==item);b.remove()})}
$('row').onclick=()=>{try{row()}catch(e){notice(e.message)}};$('create').onclick=()=>{try{const s=P.custom($('custom-title').value,$('custom-purpose').value,rows.map(x=>({title:x.t.value,done:x.d.value,route:x.r.value})));if(!events.length||confirm('Replace tab draft? Save first if needed.'))loadSeed(s)}catch(e){notice(e.message)}};
row();render();
