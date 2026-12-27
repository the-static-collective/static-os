import {inspectUsefulDelta} from '/jarvis-useful-delta.mjs';
const $=i=>document.getElementById(i),key=location.hash.slice(1)||sessionStorage.getItem('workshop-session')||'';
if(location.hash){sessionStorage.setItem('workshop-session',key);history.replaceState(null,'',location.pathname)}
async function api(op,args={}){const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Workshop-Key':key},body:JSON.stringify({op,args})}),v=await r.json();if(!r.ok)throw Error(v.error||'Local operation unavailable');return v}
const fields=['name','headline','intro','prep','services','hours','area','phone','email','demo'];
let opts,recipe,built=null,epoch=0;
function add(p,t,txt){const e=document.createElement(t);if(txt!==undefined)e.textContent=txt;p.append(e);return e}
function btn(p,label,fn){const b=add(p,'button',label);b.type='button';b.onclick=()=>Promise.resolve().then(fn).catch(e=>notice(e.message,true));return b}
function notice(text,error=false){$('notice').textContent=text;$('notice').classList.toggle('warn',error)}
function selectOptions(e,items){e.replaceChildren();for(const [key,label] of Object.entries(items)){const o=add(e,'option',label);o.value=key}}
function read(){return Object.fromEntries(fields.map(k=>[k,k==='demo'?$(k).checked:k==='services'?$(k).value.split(/\r?\n/).map(v=>v.trim()).filter(Boolean):$(k).value]))}
function changed(){++epoch;built=null;$('downloads').hidden=true;$('preview').hidden=true;$('preview').removeAttribute('srcdoc');$('preview-status').textContent='Draft changed. Build and check to see the current result.';$('seed-preview').replaceChildren();notice()}
function sectionList(){const p=$('sections');p.replaceChildren();recipe.sections.forEach((s,i)=>{const row=add(p,'div');row.className='section-row';add(row,'span',opts.blocks[s]);const move=(d)=>{[recipe.sections[i],recipe.sections[i+d]]=[recipe.sections[i+d],recipe.sections[i]];changed();sectionList()};const up=btn(row,'↑',()=>move(-1));up.setAttribute('aria-label','Move '+opts.blocks[s]+' up');up.disabled=i===0;const down=btn(row,'↓',()=>move(1));down.setAttribute('aria-label','Move '+opts.blocks[s]+' down');down.disabled=i===recipe.sections.length-1;if(['prep','visit'].includes(s))btn(row,'Remove',()=>{recipe.sections.splice(i,1);changed();sectionList()}).setAttribute('aria-label','Remove '+opts.blocks[s])});for(const s of ['prep','visit'])if(!recipe.sections.includes(s))btn(p,'Add '+opts.blocks[s],()=>{recipe.sections.push(s);changed();sectionList()})}
function load(d){recipe=JSON.parse(JSON.stringify(d.recipe));$('starter').value=recipe.starter;$('palette').value=recipe.palette;for(const k of fields){if(k==='demo')$(k).checked=d.content[k];else $(k).value=k==='services'?d.content[k].join('\n'):d.content[k]}changed();sectionList()}
function download(name,data,type){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)}
function result(){if(!built)throw Error('Build the current page first.');return built}
async function build(){const e=++epoch;$('downloads').hidden=true;const content=read();const r=JSON.parse(JSON.stringify(recipe));const status=await api('site_status',{recipe:r,content});if(e!==epoch)return;if(!status.ready){notice(status.missing[0].ask,true);$(status.missing[0].field).focus();return}
 const d=await api('site_build',{recipe:r,content});if(e!==epoch)return;
 const audit=inspectUsefulDelta({requestedOutcome:'Build a usable offline page with contact route',claim:'local-work',delivered:[{kind:'code',content:d.artifact.slice(0,5000)}]});
 if(audit.decision!=='LOCAL_WORK_PREPARED'||d.receipt.status!=='LOCAL_PAGE_PREPARED')throw Error('The local artifact check did not pass.');
 built=d;$('preview').srcdoc=d.html;$('preview').hidden=false;$('downloads').hidden=false;$('preview-status').textContent='Your site, built locally. Preview links are for inspection; open the downloaded HTML to use them.';
 $('checks').textContent='Page, section order, contact route and local artifact checks passed. Confirm real details before sharing.';
 notice(status.motif?.question?'Optional: '+status.motif.question+' You can leave that information blank.':'The page is ready to download.');
}
async function review(){const f=$('import').files[0],p=$('import-review');p.replaceChildren();if(!f||f.size>48000)throw Error('Choose one site file under 48 KB.');const packet=JSON.parse(await f.text());const d=await api('site_unpack',{packet});add(p,'p',d.checked);add(p,'p',opts.palettes[d.recipe.palette]+' · '+d.recipe.sections.map(x=>opts.blocks[x]).join(' / '));
 if(d.kind==='project')add(p,'p','Project includes copy for '+d.content.name+'.');else add(p,'p','New site identity and contact details will be blank.');
 btn(p,'Use this '+d.kind+' (replace editor draft)',()=>{load(d);p.replaceChildren();notice('Loaded '+d.kind+'. Build to check the page.');});btn(p,'Cancel',()=>p.replaceChildren())}
$('review').onclick=()=>review().catch(e=>notice(e.message,true));
$('practice').onclick=async()=>{try{load(await api('site_starter',{starter:$('starter').value,practice:true}));notice('Fictional source example loaded. Edit anything before building.')}catch(e){notice(e.message,true)}};
$('blank').onclick=async()=>{try{load(await api('site_starter',{starter:$('starter').value}));notice('Blank site ready.')}catch(e){notice(e.message,true)}};
$('palette').onchange=()=>{recipe.palette=$('palette').value;changed()};
for(const k of fields)$(k).addEventListener('input',changed);
$('build').onclick=()=>build().catch(e=>notice(e.message,true));
$('phone-view').onclick=()=>{const narrow=$('preview').classList.toggle('phone');$('phone-view').textContent=narrow?'Wide view':'Phone view'};
$('download-html').onclick=()=>{const d=result();download('index.html',d.html,'text/html')};
$('download-project').onclick=async()=>{try{const d=result(),e=epoch;const p=await api('site_pack',{kind:'project',recipe:d.recipe,content:d.content});if(e===epoch)download('my-site.project.json',JSON.stringify(p,null,2),'application/json')}catch(e){notice(e.message,true)}};
$('download-template').onclick=async()=>{try{const d=result(),e=epoch;const p=await api('site_pack',{kind:'template',recipe:d.recipe});if(e!==epoch)return;const host=$('seed-preview');host.replaceChildren();add(host,'h3','A new seed from this site');add(host,'p','This keeps your look and block order. Name, descriptions, services, hours and contact details are removed.');add(host,'p',opts.palettes[d.recipe.palette]+' · '+d.recipe.sections.map(x=>opts.blocks[x]).join(' / '));btn(host,'Save reusable template',()=>download('my-site.template.json',JSON.stringify(p,null,2),'application/json'));btn(host,'Cancel',()=>host.replaceChildren())}catch(e){notice(e.message,true)}};
(async()=>{try{opts=await api('site_options');selectOptions($('starter'),opts.patterns);selectOptions($('palette'),opts.palettes);$('source-status').textContent='Our existing sources found: Jubilee local-service patterns + WebZ One Thing design. Verified local pins.';$('sources').textContent=JSON.stringify({atlas:opts.atlas.title,route:opts.route.status,sources:opts.sources},null,2);load(await api('site_starter',{starter:'auto-repair'}));$('preview-status').textContent='Load a fictional example or enter your own details.'}catch(e){notice(e.message,true)}})();
