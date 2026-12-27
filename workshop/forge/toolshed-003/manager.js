'use strict';
const $=id=>document.getElementById(id);
let key=location.hash.slice(1)||sessionStorage.getItem('toolshed-session')||'';
if(location.hash){sessionStorage.setItem('toolshed-session',key);history.replaceState(null,'',location.pathname)}
let state=null,candidate=null;
async function api(op,args={}){
 const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-ToolShed-Key':key},body:JSON.stringify({op,...args})});
 const data=await r.json(); if(!r.ok)throw Error(data.error||'Held');return data;
}
const say=(s,err=false)=>{$('status').textContent=s;$('status').classList.toggle('danger',err)};
async function refresh(){
 state=await api('status');const a=state.active;
 $('active').textContent=a?(a.state==='ready'?'Installed: '+a.release+' · '+state.releases[a.release]:'Held: '+a.reason):'Not installed yet. Choose a release below.';
 $('open').hidden=!a||a.state!=='ready';
 const h=$('history');h.replaceChildren();
 const previous=[...new Set(state.history.map(x=>x.to))].filter(id=>id!==a?.id);
 if(!previous.length)h.textContent='No earlier activated release yet.';
 for(const id of previous){const b=document.createElement('button');const rec=state.builds.find(x=>x.id===id);b.textContent='Return to '+(rec?.release||'held version');b.disabled=rec?.state!=='checked';b.onclick=()=>guard(async()=>{if(!confirm('Activate the earlier checked build? Your book remains in its current storage.'))return;await api('rollback',{id,expected:state.active?.id||null,confirm:true});candidate=null;$('candidate').hidden=true;await refresh();say('Earlier build is active. Reload any open book.');});h.append(b)}
}
let busy=false;async function guard(fn){if(busy)return;busy=true;$('prepare').disabled=$('activate').disabled=true;try{await fn()}catch(e){say(e.message,true)}finally{busy=false;$('prepare').disabled=$('activate').disabled=false}}
$('prepare').onclick=()=>guard(async()=>{say('Building and checking exact pinned source…');candidate=await api('prepare',{release:$('release').value,confirm:true});$('candidate').hidden=false;$('checked').textContent='Checked release '+candidate.release+'. The active version is unchanged.';$('digest').textContent='Output SHA-256: '+candidate.output_sha256;say('Build passed. You decide whether to activate it.')});
$('activate').onclick=()=>guard(async()=>{if(!candidate)return;if(!confirm('Activate this checked release? Close or reload the open book tab afterwards.'))return;await api('activate',{id:candidate.id,expected:state.active?.id||null,confirm:true});$('candidate').hidden=true;candidate=null;await refresh();say('Activated. Your book remains at the same local address.')});
refresh().catch(e=>say(e.message,true));
