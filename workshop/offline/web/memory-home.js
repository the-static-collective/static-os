const $=id=>document.getElementById(id),key=location.hash.slice(1)||sessionStorage.getItem('workshop-session')||'';
if(location.hash){sessionStorage.setItem('workshop-session',key);history.replaceState(null,'',location.pathname)}
const msg=v=>$('status').textContent=v;
async function api(op,args={}){const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Workshop-Key':key},body:JSON.stringify({op:'memory_'+op,args})}),v=await r.json();if(!r.ok)throw Error(v.error||'Local operation failed');return v}
const add=(parent,t,text,cl)=>{const e=document.createElement(t);if(text!==undefined)e.textContent=text;if(cl)e.className=cl;parent.append(e);return e};
const btn=(p,t,f)=>{const b=add(p,'button',t);b.type='button';b.onclick=()=>Promise.resolve().then(f).catch(e=>msg(e.message));return b};
const on=(id,f)=>$(id).onclick=()=>Promise.resolve().then(f).catch(e=>msg(e.message));
async function capture(app,path){if(!$('confirm').checked)throw Error('Confirm local memory capture first.');msg('Reading selected native memory…');const v=await api('capture',{app,path,confirmed:true});msg(v.result+' · '+v.id.slice(0,16));await refresh()}
async function refresh(){const v=await api('status',{query:$('query').value,history:$('history').checked});$('home').textContent='Shared home: '+v.home;const p=$('native');p.replaceChildren();
 for(const r of v.native){const c=add(p,'article');add(c,'h3',r.name);add(c,'span',r.status,'badge');if(r.path)add(c,'p',r.path,'quiet');add(c,'p',r.note,'quiet');if(['workshop','ghot'].includes(r.app)&&r.status==='present')btn(c,r.app==='workshop'?'Keep private notebook snapshot':'Keep private drive summary',()=>capture(r.app))}
 const q=$('cards');q.replaceChildren();if(!v.cards.length)add(q,'p','No captured memory cards yet.');
 for(const r of v.cards){const c=add(q,'article');add(c,'span',r.app+' · '+r.visibility,'badge '+(r.visibility==='private'?'private':''));add(c,'h3',r.title);add(c,'p',r.summary);add(c,'small',r.id.slice(0,12)+' · '+r.created+(r.parent?' · revises '+r.parent.slice(0,12):''));btn(c,'Review memory',()=>review(r.id))}
}
async function review(id){const v=await api('read',{id}),d=$('detail');d.replaceChildren();add(d,'h3',v.title);add(d,'p',v.kind+' · '+v.visibility);add(d,'p',v.summary);const det=add(d,'details');add(det,'summary','Inspect exact captured data (private if applicable)');add(det,'pre',JSON.stringify(v,null,2));
 if(v.app==='human'&&v.visibility==='shared'){btn(d,'Withdraw this insight from app discovery',async()=>{await api('withdraw',{id,confirmed:true});msg('Withdrawn. Previous version retained privately.');d.replaceChildren();await refresh()});return}
 add(d,'h3','Share only a useful insight');add(d,'p','Write what another app should know. The native payload and path are not copied. Shared means discoverable by other cooperating local apps.');
 const title=add(d,'input');title.placeholder='Short insight title';title.maxLength=180;const summary=add(d,'textarea');summary.placeholder='What did we learn?';summary.maxLength=1800;const l=add(d,'label'),ok=add(l,'input');ok.type='checkbox';l.append(document.createTextNode(' I reviewed this exact text for local cross-app discovery.'));
 btn(d,'Keep shared insight',async()=>{const r=await api('link',{id,title:title.value,summary:summary.value,confirmed:ok.checked});msg('Shared insight '+r.result+' · '+r.id.slice(0,12));d.replaceChildren();await refresh()})
}
on('search',refresh);on('toast',()=>capture('toaster',$('toaster').value));on('verify',async()=>{const v=await api('verify');msg(v.state+' · '+v.cards+' cards. '+v.note)});on('save-backup',async()=>{const v=await api('backup',{path:$('backup').value,confirmed:$('confirm').checked});msg('Backup: '+v.path+' · '+v.cards+' cards · SHA '+v.sha256)});refresh().catch(e=>msg(e.message));
