(()=>{const $=id=>document.getElementById(id),key=sessionStorage.getItem('workshop-session')||location.hash.slice(1);let current=null,busy=false,editing=false;
const say=(id,s)=>$(id).textContent=s,el=(p,t,s)=>{const e=document.createElement(t);e.textContent=s;p.append(e);return e};
async function api(op,args={}){const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Workshop-Key':key},body:JSON.stringify({op:'heartbeat_'+op,args})});const v=await r.json();if(!r.ok)throw Error(v.error);return v}
const local=t=>t==null?'not scheduled':new Date(t*1000).toLocaleString();
function render(v){current=v;const p=v.policy,body=p?.body,holds=v.interrupted_or_active;
say('hb-state',(body?.enabled?'Enabled · next due '+local(p.next_due):'Paused · no scheduled tick')+(holds?' · active or held tick '+holds.id+'; inspect before retrying.':'')+(body?.harvest?' · lesson grant until '+local(body.harvest_until):' · notices only'));
if(!editing){$('hb-interval').value=body?.interval_minutes||15;$('hb-harvest').checked=!!body?.harvest&&body.harvest_until>v.now;$('hb-power').checked=$('hb-harvest').checked&&body?.allow_unknown_power}
const h=$('hb-inbox');h.replaceChildren();if(!v.notices.length)el(h,'p','No local review notices yet.');for(const n of v.notices){const c=el(h,'div','');c.className='card';el(c,'strong',n.body.title+(n.ack?' · seen':''));el(c,'p',n.body.detail);if(n.body.date)el(c,'p','Date you entered: '+n.body.date);if(!n.ack){const b=el(c,'button','Mark seen');b.onclick=wrap(async()=>{render(await api('ack',{id:n.id,confirmed:true}))})}}
const hist=$('hb-history');hist.replaceChildren();for(const t of v.ticks){const c=el(hist,'div','');c.className='card';el(c,'strong',t.status+' · '+local(t.started));if(t.receipt){const r=t.receipt;el(c,'p','New notices: '+(r.new_notices??'—')+' · collapsed missed intervals: '+(r.collapsed_intervals??'—')+' · '+(r.harvest?.state||r.outcome||'')+' · '+(r.harvest?.attempts??0)+' jobs');if(r.error)el(c,'p',r.error);if(r.harvest?.reason)el(c,'p',r.harvest.reason)}}
}
function wrap(fn){return async()=>{if(busy)return;busy=true;try{await fn()}catch(e){say('hb-message',e.message)}finally{busy=false}}}
async function refresh(){render(await api('status'))}
for(const id of ['hb-interval','hb-harvest','hb-power'])$(id).onchange=()=>{editing=true;if(!$('hb-harvest').checked)$('hb-power').checked=false};
function configure(enabled){return async()=>{const harvest=enabled&&$('hb-harvest').checked;const p=await api('configure',{enabled,interval_minutes:Number($('hb-interval').value),harvest,allow_unknown_power:harvest&&$('hb-power').checked,confirmed:true,expected_revision:current?.policy?.revision||0});editing=false;await refresh();say('hb-message',enabled?'Saved. Start the local watcher to perform ticks.':'Paused. A currently running local lesson job may finish.')}}
$('hb-save').onclick=wrap(configure(true));$('hb-pause').onclick=wrap(configure(false));$('hb-refresh').onclick=wrap(refresh);wrap(refresh)();setInterval(wrap(refresh),30000)
})();
