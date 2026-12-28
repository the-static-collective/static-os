window.addEventListener('load',()=>{(()=>{try{const x=JSON.parse(sessionStorage.getItem('planz-handoff')||'null');if(!x||typeof x.title!=='string'||typeof x.done!=='string'||typeof x.query!=='string')return;
const route={desk:'/',research:'/advanced',school:'/school',site:'/site-forge',ground:'/settlement',habit:'/kairos'}[x.route];if(location.pathname!==route)return;
const w=document.createElement('section');w.className='panel';w.style.margin='12px 0';const h=document.createElement('strong');h.textContent='From PlanZ · '+x.title;w.append(h);const p=document.createElement('p');p.textContent='Check before returning: '+x.done;w.append(p);const a=document.createElement('a');a.href='/planz';a.textContent='Return to plan and report what happened';w.append(a);document.querySelector('main').prepend(w);
if(x.route==='desk')document.getElementById('need').value=x.query.slice(0,320);
if(x.route==='research')document.getElementById('goal').value=x.query.slice(0,500);
if(x.route==='ground'){document.getElementById('tab-real').click();document.getElementById('need').value=x.query.slice(0,100)}
if(x.route==='site'){const hint=document.createElement('p');hint.textContent='Draft purpose: '+x.query;w.append(hint)}
sessionStorage.removeItem('planz-handoff');}catch{}})();
});
