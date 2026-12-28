window.addEventListener('load',()=>{try{const d=JSON.parse(sessionStorage.getItem('first-fruit-handoff')||'null');if(!d||d.route!==location.pathname||typeof d.need!=='string'||typeof d.check!=='string')return;
 const wrap=document.createElement('section');wrap.className='panel';const h=document.createElement('h2');h.textContent='First Fruit · one agreed outcome';wrap.append(h);
 const p=document.createElement('p');p.textContent=d.need+' | Check: '+d.check;wrap.append(p);
 const a=document.createElement('a');a.href='/first-fruit';a.textContent='Return with the actual artifact';wrap.append(a);document.querySelector('main').prepend(wrap);
 if(d.route==='/'){document.getElementById('need').value=d.skill==='files'?d.need:''}if(d.route==='/advanced'){const g=document.getElementById('goal');if(g)g.value=d.need.slice(0,500)}
}catch{}});
