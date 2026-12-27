'use strict';
const $=id=>document.getElementById(id),key=location.hash.slice(1)||sessionStorage.getItem('workshop-session')||'';
if(location.hash){sessionStorage.setItem('workshop-session',key);history.replaceState(null,'',location.pathname)}
async function api(op,args={}){const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Workshop-Key':key},body:JSON.stringify({op,args})}),d=await r.json();if(!r.ok)throw Error(d.error||'Local request failed');return d}
const add=(p,t,v,c)=>{const e=document.createElement(t);if(v!==undefined)e.textContent=v;if(c)e.className=c;p.append(e);return e};
function btn(p,label,fn,primary=false){const b=add(p,'button',label,primary?'primary':'');b.type='button';b.onclick=async()=>{try{await fn()}catch(e){notice(e.message,true,$('habit').hidden?'game':'habit')}};return b}
function notice(s='',bad=false,mode='game'){$(mode+'-notice').textContent=s;$(mode+'-notice').classList.toggle('warn',bad)}
function dl(name,value){const a=add(document.body,'a');a.href=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)+'\n'],{type:'application/json'}));a.download=name;a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},1000)}
let token=null,state=null,busy=false;
function render(){
 $('board').hidden=false;const d=$('dashboard');d.replaceChildren();add(d,'h2',state.title);add(d,'p',state.story);const meters=add(d,'div',undefined,'meters');for(const [name,value] of [['Time',state.turn+' / '+state.horizon],['Energy',state.energy+' / '+state.capacity],['Practice value',state.score]]){const m=add(meters,'div',undefined,'meter');add(m,'span',name,'quiet');add(m,'strong',value)}
 add(d,'p',state.possible_worlds>1?'More than one possible world remains. The companion cannot see which one is real.':'The relevant conditions are known in this practice world.','quiet');
 const tasks=$('tasks');tasks.replaceChildren();for(const t of state.tasks){const row=add(tasks,'div',undefined,'task-row');add(row,'strong',t.title+(t.done?' · DONE':''));add(row,'p','Duration '+t.duration+' · energy '+t.energy+' · value '+t.value+' · '+(t.prepared?'prepared':t.needs_preparation?'needs preparation':'no setup needed'),'quiet');add(row,'p','Possible windows: '+t.windows.map(w=>w?w[0]+' to '+w[1]:'not available').join(' / '))}
 const actions=$('actions');actions.replaceChildren();if(state.ended){add(actions,'h3','This practice day is finished.');btn(actions,'Play this day again',()=>start(state.scenario),true)}else for(const a of state.actions)btn(actions,a.label,()=>step(a.id));
 const trace=$('trace');trace.replaceChildren();for(const x of state.trace)add(trace,'li',x.action+' · turn '+x.from+' → '+x.to+(x.value?' · +'+x.value+' practice value':''));
 const w=$('witness');w.replaceChildren();if(state.witness){add(w,'p','Independent replay passed. Value: '+state.witness.value+'.','status');add(w,'p','Actual simulated completions: '+(state.witness.completed.join(', ')||'none')+'.');btn(w,'Save practice witness',()=>dl('kairos-practice.json',{scenario:state.scenario,trace:state.trace,witness:state.witness}))}
 hint();notice()
}
function hint(force=false){const a=$('advice');a.replaceChildren();if(!state)return;if($('hide-hints').checked&&!force){add(a,'p','Make your own prediction first.');return}add(a,'h2',state.suggestion.label);add(a,'p',state.suggestion.why);if(state.question)add(a,'p','Native MOTIF: '+state.question.result+' · preference '+state.question.mode,'quiet')}
$('hide-hints').onchange=()=>hint();$('show-hint').onclick=()=>hint(true);
async function start(id){if(busy)return;busy=true;try{const d=await api('kairos_start',{scenario:id});token=d.token;state=d.state;render()}finally{busy=false}}
async function step(action){if(busy)return;busy=true;try{const d=await api('kairos_step',{token,action});state=d.state;render()}finally{busy=false}}
$('compare').onclick=async()=>{try{const r=await api('kairos_compare');const box=$('comparison');box.replaceChildren();for(const [id,rows] of Object.entries(r))for(const x of rows){const el=add(box,'div',undefined,'compare-row');add(el,'strong',id+' / world '+(x.world+1)+': Kairos '+x.kairos.score+' · first-available '+x.busy_first.score);add(el,'p','Kairos: '+x.kairos.actions.join(' → '),'quiet');add(el,'p','Baseline: '+x.busy_first.actions.join(' → '),'quiet')}btn(box,'Download replay comparisons',()=>dl('kairos-comparison.json',r))}catch(e){notice(e.message,true)}};
api('kairos_cases').then(rows=>{const p=$('cases');p.className='case-grid';for(const c of rows){const b=add(p,'div',undefined,'day-card');add(b,'h3',c.title);add(b,'p',c.story);btn(b,'Play '+c.title,()=>start(c.id),true)}}).catch(e=>notice(e.message,true));
// Native Reclamation event core + DVOTE door receipt shape. This is private, manual self-report only.
const R=window.Reclamation;let book=R.newState(),lastReceipt=null;
const setTab=habit=>{$('game').hidden=habit;$('habit').hidden=!habit;$('tab-game').classList.toggle('primary',!habit);$('tab-habit').classList.toggle('primary',habit);if(habit)habitRender()};
$('tab-game').onclick=()=>setTab(false);$('tab-habit').onclick=()=>setTab(true);
function event(type,data){book=R.append(book,type,data)}
function receipt(q,door,note,obj=null){
 // Shape follows DVOTE app.js save-witness handler; local campaign and no authority.
 lastReceipt={schema:'dvote.witness-receipt.v1',id:crypto.randomUUID(),date:new Date().toISOString(),campaignId:'kairos-habit-001',campaignVersion:'1.0.0',day:1,encounterId:q.id,encounter:q.title,doorId:door.toLowerCase(),door,disposition:door.toLowerCase(),weather:null,note,object:obj};
}
function habitRender(){
 const p=R.project(book),box=$('habit-quests');box.replaceChildren();for(const q of Object.values(p.quests)){const row=add(box,'div',undefined,'task-row');add(row,'strong',q.title);add(row,'p',q.action,'quiet');if(p.held[q.id]!==undefined)add(row,'p','Return point: '+p.held[q.id],'quiet');if(p.available.some(x=>x.id===q.id)&&!p.focus)btn(row,'Choose '+q.title,()=>{event('focus',{id:q.id});habitRender()},true);if(p.done[q.id]===R.day())add(row,'p','Self-reported done today','status')}
 const action=$('habit-action');action.replaceChildren();if(p.focus){const q=p.quests[p.focus];add(action,'h3',q.title);add(action,'p','What happened, or what is still missing?');const note=add(action,'textarea');note.id='habit-note';note.maxLength=500;const l=add(action,'label','Leave the next step ready','inline'),ck=add(l,'input');ck.type='checkbox';ck.id='habit-ready';l.append(document.createTextNode(' · '+q.ready));
 btn(action,'TAKE · record actual result',()=>{event('complete',{id:q.id,note:note.value,ready:ck.checked});receipt(q,'TAKE',note.value,ck.checked?q.ready:null);habitRender()},true);
 btn(action,'HOLD · leave a return point',()=>{event('hold',{id:q.id,note:note.value});receipt(q,'HOLD',note.value);habitRender()});
 btn(action,'PASS · release without completion',()=>{event('release',{id:q.id});receipt(q,'PASS',note.value);habitRender()});
 }else add(action,'p','No active task. Rest, return later, or choose one when ready.','quiet');
 const doors=$('habit-doors');doors.replaceChildren();if(!p.doors.length)add(doors,'p','Nothing marked ready yet. That’s okay.');for(const d of p.doors){add(doors,'h3',d.title);add(doors,'p',d.note)}
 const future=new Date();future.setDate(future.getDate()+1);const next=R.project(book,R.day(future));add(doors,'p','Tomorrow’s daily tasks can reopen: '+next.available.filter(q=>q.repeat==='daily').map(q=>q.title).join(', ')+'.','quiet');
 $('habit-receipt').textContent=lastReceipt?lastReceipt.door+' · '+lastReceipt.encounter+' · '+(lastReceipt.note||'No note'):'Nothing recorded yet.';$('save-receipt').disabled=!lastReceipt;
}
$('add-task').onclick=()=>{try{const title=$('custom-title').value.trim(),ready=$('custom-ready').value.trim();event('add',{id:'custom-'+crypto.randomUUID(),title,field:'Formation',repeat:'repeat',minutes:5,action:title,ready});$('custom-title').value='';$('custom-ready').value='';habitRender();notice('Added a task.',false,'habit')}catch(e){notice(e.message,true,'habit')}};
$('save-habit').onclick=()=>dl('kairos-private-notebook.json',book);$('save-receipt').onclick=()=>{if(lastReceipt)dl('dvote-witness-receipt.json',lastReceipt)};
$('open-habit').onclick=async()=>{try{const f=$('habit-file').files[0];if(!f||f.size>1000000)throw Error('Choose a notebook under 1 MB.');const parsed=JSON.parse(await f.text());if(!parsed||parsed.schema!==1||!Array.isArray(parsed.events)||parsed.events.length>1000)throw Error('Notebook not recognized or too large.');const restored=R.validate(parsed);const box=$('habit-import');box.replaceChildren();add(box,'p',restored.events.length+' local events checked. Replace the unsaved notebook?');btn(box,'Replace notebook',()=>{book=restored;lastReceipt=null;box.replaceChildren();habitRender()});btn(box,'Cancel',()=>box.replaceChildren())}catch(e){notice(e.message,true,'habit')}};
habitRender()
const groundDraft=sessionStorage.getItem('settlement-habit-prefill');
if(groundDraft){sessionStorage.removeItem('settlement-habit-prefill');try{const d=JSON.parse(groundDraft);if(typeof d.title==='string'&&typeof d.ready==='string'){setTab(true);$('custom-title').value=d.title.slice(0,100);$('custom-ready').value=d.ready.slice(0,250);notice('Living Ground prepared a draft task. Edit it and choose Add task when you are ready.',false,'habit')}}catch{}}
