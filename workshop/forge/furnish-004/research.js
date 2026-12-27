'use strict';
const $=id=>document.getElementById(id),el=(p,t,text)=>{const e=document.createElement(t);e.textContent=text;p.append(e);return e};
let key=location.hash.slice(1)||sessionStorage.getItem('workshop-session')||'',token=null,latest=null,busy=false;
if(location.hash){sessionStorage.setItem('workshop-session',key);history.replaceState(null,'',location.pathname)}
async function api(op,args={}){const r=await fetch('/api',{method:'POST',headers:{'X-Workshop-Key':key,'Content-Type':'application/json'},body:JSON.stringify({op:'research_'+op,args})}),d=await r.json();if(!r.ok)throw Error(d.error);return d}
const say=t=>$('status').textContent=t;const wrap=f=>async()=>{if(busy)return;busy=true;try{await f()}catch(e){say(e.message)}finally{busy=false}};
function render(r,saved=false){latest=r;$('results').replaceChildren();$('keep').hidden=saved||r.state!=='ready';if(!r.items.length)el($('results'),'p',r.note||'No matching excerpt in this bounded search.');for(const i of r.items){const div=el($('results'),'div','');div.className='row';el(div,'strong',i.title);el(div,'p',i.excerpt);const m=el(div,'div',i.status+' · '+i.ref.card.slice(0,12));m.className='muted'}}
async function refresh(){const r=await api('status');const h=$('history');h.replaceChildren();if(!r.returns.length)el(h,'p','No results kept yet.');for(const row of r.returns){el(h,'p',row.title+' · '+row.summary);const b=el(h,'button','Open kept result');b.onclick=wrap(async()=>{render(await api('return',{id:row.id}),true);say('Returned from private memory, without rereading the original file.')})}}
$('search').onclick=wrap(async()=>{render(await api('search',{scope:$('scope').value,query:$('query').value}));say('Search completed locally.')});
$('preview').onclick=wrap(async()=>{const p=await api('preview',{path:$('path').value});token=p.token;$('plan').textContent=p.filename+' · '+p.bytes+' bytes · metadata only';$('import').hidden=false;say('Preview only. Confirm to create a private index of this source.')});
$('path').oninput=()=>{token=null;$('import').hidden=true;$('plan').textContent=''};
$('import').onclick=wrap(async()=>{const t=token;token=null;$('import').hidden=true;say('Indexing the selected record…');const r=await api('import',{token:t,confirmed:true});say('Local indexing '+r.status+'. Original file unchanged.');$('scope').value='local';await refresh()});
$('keep').onclick=wrap(async()=>{await api('keep',{id:latest.sha256,confirmed:true});$('keep').hidden=true;say('Kept in your private memory.');await refresh()});refresh().catch(e=>say(e.message))
