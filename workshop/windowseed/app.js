(() => {
 const $=id=>document.getElementById(id), el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
 const KEY='windowseed-001.active-book.v1', VIEW='windowseed-001.spread.v1';
 let book=null,spread=0,pendingSeed=null,editing=null,activeSide='today',photoData='',drawingDirty=false,drawOld='',drawingReady=false,photoTicket=0;
 function status(text,error=false){$('status').textContent=text;$('status').classList.toggle('error',error)}
 function save(){
  try{localStorage.setItem(KEY,JSON.stringify(book));localStorage.setItem(VIEW,String(spread));status('Saved on this device · portable backup recommended.');return true}
  catch(e){status('Browser could not save this volume. Your open book is still here. Download a portable book now.',true);return false}
 }
 function commit(b){book=W.validateBook(b);save();render()}
 function change(fn){try{const b=W.clone(book);fn(b);commit(b);return true}catch(e){status(e.message,true);return false}}
 function opt(s,v,t){const o=el('option',t);o.value=v;s.append(o)}
 function fillSelect(s,items){s.replaceChildren();for(const [v,t] of items)opt(s,v,t)}
 function button(t,fn,cls){const b=el('button',t,cls);b.type='button';b.addEventListener('click',fn);return b}
 function download(data,name){const blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=el('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500)}
 function filename(title){return title.replace(/[^a-zA-Z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,60)||'windowseed'}
 function exportBook(){if(book){try{download(window.GardenDesk?.exportBook(book)??W.validateBook(book),filename(book.title)+'.windowseed-book.json')}catch(e){status(e.message,true)}}}
 function confirmReplace(){return !book||confirm('Replace the currently open local book? Save a portable book first if you want to keep it.')}
 function openNew(seed=null){if(!confirmReplace())return;pendingSeed=seed;if(seed){fillSelect($('startSeed'),[['received',seed.title],...W.seeds.map((s,i)=>[String(i),s.title])]);$('startSeed').value='received'}else fillSelect($('startSeed'),W.seeds.map((s,i)=>[String(i),s.title]));$('title').value='';$('backBook').hidden=!book;$('workspace').hidden=true;$('landing').hidden=false;$('title').focus();status('Name a new volume. The previous book remains saved until you create this one.')}
 function makeBook(title,count,seed){spread=0;commit(W.createBook(title,count,seed));pendingSeed=null}
 function openDialog(id){$(id).showModal()}
 function closeDialog(id){$(id).close()}
 function render(){
  if(!book)return;
  spread=Math.max(0,Math.min(book.count-1,spread));
  $('landing').hidden=true;$('workspace').hidden=false;$('exportBook').disabled=$('printBook').disabled=false;
  $('bookTitle').textContent=book.title;$('seedTitle').textContent=book.seed.title;$('seedRule').textContent=book.seed.rule;$('pageNumber').textContent=(spread+1)+' / '+book.count;$('prev').disabled=spread===0;$('next').disabled=spread===book.count-1;$('voices').textContent=book.voices.map(v=>v.name).join(' · ');
  $('invitations').replaceChildren();
  for(const i of book.invitations.filter(i=>i.spread===spread)){
   const d=el('div',undefined,'inv');d.dataset.status=i.status;d.dataset.invitation=i.id;
   d.append(el('div',i.status==='offered'?'OFFERED':i.status==='accepted'?'ACCEPTED · INVITATION':'DECLINED · NO PENALTY','eyebrow'),el('p',i.text));
   const tools=el('div',undefined,'tools');
   if(i.status!=='accepted')tools.append(button('Accept',()=>change(b=>b.invitations.find(x=>x.id===i.id).status='accepted')));
   tools.append(button('Alter',()=>{const t=prompt('Change this invitation. The original remains in your book.',i.text);if(t&&t.trim()&&t.length<=600)change(b=>{const a=b.invitations.find(x=>x.id===i.id);a.text=t;a.status='offered'})}),button('Pin to tomorrow',()=>{openMaterial('tomorrow',null,i.text)}));
   if(i.status!=='declined')tools.append(button('Decline',()=>change(b=>b.invitations.find(x=>x.id===i.id).status='declined')));
   if(i.status==='accepted')tools.append(button('Preserve something',()=>openMaterial('today',null,'',i.id)));
   d.append(tools);$('invitations').append(d);
  }
  for(const side of ['tomorrow','today']){
   const paper=$(side);paper.replaceChildren();const materials=book.materials.filter(m=>m.spread===spread&&m.side===side);paper.classList.toggle('empty',!materials.length);
   for(const m of materials){
    const d=el('article',undefined,'material '+m.color);d.tabIndex=0;d.dataset.material=m.id;d.style.left=m.x+'%';d.style.top=m.y+'%';d.style.width=m.w+'%';d.style.transform='rotate('+m.rotation+'deg)';
    const who=el('div',undefined,'who');who.append(el('span',book.voices.find(v=>v.id===m.voice).name));const pencil=button('✎',()=>openMaterial(side,m),'edit');pencil.setAttribute('aria-label','Edit scrap');who.append(pencil);d.append(who);
    if(m.kind!=='note'){const img=el('img');img.src=m.image;img.alt=m.text||m.kind;d.append(img)}
    if(m.text)d.append(el('div',m.text,'body'));
    if(m.invitation)d.append(el('div','↳ A response to an invitation','link'));
    if(m.replyTo){const p=book.materials.find(x=>x.id===m.replyTo);if(p)d.append(el('div','↳ Reply to '+book.voices.find(v=>v.id===p.voice).name+': '+p.text.slice(0,42),'link'))}
    d.addEventListener('keydown',e=>{if(e.target!==d)return;if(e.key==='Enter'){e.preventDefault();openMaterial(side,m)}else if(['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();change(b=>{let a=b.materials.find(x=>x.id===m.id);a.x=Math.max(0,Math.min(95,a.x+(e.key==='ArrowRight'?2:e.key==='ArrowLeft'?-2:0)));a.y=Math.max(0,Math.min(95,a.y+(e.key==='ArrowDown'?2:e.key==='ArrowUp'?-2:0)))});document.querySelector('[data-material="'+CSS.escape(m.id)+'"]')?.focus()}});
    d.addEventListener('pointerdown',e=>{
     if(e.target.closest('button')||e.button!==0)return;
     const bounds=paper.getBoundingClientRect(),start={x:e.clientX,y:e.clientY,mx:m.x,my:m.y};let moved=false,x=m.x,y=m.y;
     d.setPointerCapture(e.pointerId);
     const move=e=>{let dx=e.clientX-start.x,dy=e.clientY-start.y;if(Math.abs(dx)+Math.abs(dy)>4)moved=true;if(!moved)return;x=Math.round(Math.max(0,Math.min(95,start.mx+100*dx/bounds.width)));y=Math.round(Math.max(0,Math.min(95,start.my+100*dy/bounds.height)));d.style.left=x+'%';d.style.top=y+'%'};
     const done=e=>{d.removeEventListener('pointermove',move);d.removeEventListener('pointerup',done);d.removeEventListener('pointercancel',cancel);if(moved)change(b=>{const a=b.materials.find(x=>x.id===m.id);a.x=x;a.y=y})};
     const cancel=()=>{d.removeEventListener('pointermove',move);d.removeEventListener('pointerup',done);d.removeEventListener('pointercancel',cancel);d.style.left=m.x+'%';d.style.top=m.y+'%'};
     d.addEventListener('pointermove',move);d.addEventListener('pointerup',done);d.addEventListener('pointercancel',cancel);
    });paper.append(d)
   }
  }
  $('countMaterials').textContent=book.materials.filter(m=>m.spread===spread).length+' materials · blank space belongs here too';window.GardenDesk?.bookChanged(book);
 }
 fillSelect($('startSeed'),W.seeds.map((s,i)=>[String(i),s.title]));
 try{const raw=localStorage.getItem(KEY);if(raw){book=W.validateBook(JSON.parse(raw));spread=Number(localStorage.getItem(VIEW))||0;render();status('Your book is back. Everything saved locally is here.')}}catch(e){status('Could not reopen the local book. Open a portable backup if you have one.',true)}
 $('createForm').addEventListener('submit',e=>{e.preventDefault();try{makeBook($('title').value.trim(),Number($('count').value),$('startSeed').value==='received'?pendingSeed:W.seeds[Number($('startSeed').value)])}catch(e){status(e.message,true)}});
 $('jumpSeed').onclick=()=>$('seedShelf').scrollIntoView({behavior:'smooth'});$('backBook').onclick=()=>{render();status('Returned to the open book.')};$('newBook').onclick=()=>openNew();$('openBook').onclick=()=>$('bookFile').click();$('exportBook').onclick=exportBook;$('printBook').onclick=()=>window.print();
 $('bookFile').onchange=async()=>{try{const f=$('bookFile').files[0];if(!f)return;if(f.size>9e6)throw Error('Book file is too large.');const parsed=JSON.parse(await f.text());const loaded=typeof Garden!=='undefined'?Garden.unpack(parsed):{book:W.validateBook(parsed),garden:null};if(confirmReplace()){spread=0;commit(loaded.book);if(loaded.garden)window.GardenDesk?.restore(loaded.garden,loaded.book)}}catch(e){status(e.message,true)}finally{$('bookFile').value=''}};
 $('prev').onclick=()=>{spread--;save();render()};$('next').onclick=()=>{spread++;save();render()};
 $('deal').onclick=()=>change(b=>b.invitations.push(...W.deal(b,spread)));
 $('customInvite').onclick=()=>{const t=prompt('Write an invitation. Anyone may change or decline it.');if(t&&t.trim())change(b=>b.invitations.push(W.addInvitation(b,spread,t.trim())))};
 $('addVoice').onclick=()=>{const name=prompt('Name or nickname of the contributor. Use only what they want recorded.');if(name&&name.trim()&&name.length<=60)change(b=>b.voices.push({id:W.uuid(),name:name.trim()}))};
 $('invent').onclick=()=>{$('customTitle').value='';$('customRule').value='';$('customPrompts').value='';$('seedError').textContent='';openDialog('seedDialog')};
 $('seedForm').onsubmit=e=>{e.preventDefault();try{const s=W.validateSeed({schema:W.SEED,title:$('customTitle').value.trim(),rule:$('customRule').value.trim(),prompts:$('customPrompts').value.split(/\n/).map(x=>x.trim()).filter(Boolean)});if(change(b=>b.seed=s))closeDialog('seedDialog')}catch(e){$('seedError').textContent=e.message}};
 $('chooseSeed').onclick=()=>{$('choices').replaceChildren(...W.seeds.map(s=>{const d=el('div',undefined,'inv');d.append(el('h3',s.title),el('p',s.rule),button('Use seed',()=>{if(change(b=>b.seed=W.clone(s)))closeDialog('choiceDialog')}));return d}));openDialog('choiceDialog')};
 $('exportSeed').onclick=()=>{$('sharePreview').textContent=JSON.stringify(W.validateSeed(book.seed),null,2);openDialog('shareDialog')};$('downloadSeed').onclick=()=>{download(W.validateSeed(book.seed),filename(book.seed.title)+'.windowseed-seed.json');closeDialog('shareDialog')};
 $('importSeed').onclick=$('landingImport').onclick=()=>$('seedFile').click();
 $('seedFile').onchange=async()=>{try{const f=$('seedFile').files[0];if(!f)return;if(f.size>30000)throw Error('Seed file is too large.');pendingSeed=W.validateSeed(JSON.parse(await f.text()));$('receivedTitle').textContent=pendingSeed.title;$('receivedRule').textContent=pendingSeed.rule;$('receivedPrompts').replaceChildren(...pendingSeed.prompts.map(t=>el('li',t)));$('receiveCurrent').hidden=!book;openDialog('receiveDialog')}catch(e){status(e.message,true)}finally{$('seedFile').value=''}};
 $('receiveNew').onclick=()=>{const s=pendingSeed;closeDialog('receiveDialog');openNew(s)};$('receiveCurrent').onclick=()=>{if(book&&change(b=>b.seed=W.clone(pendingSeed)))closeDialog('receiveDialog')};
 document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>closeDialog(b.dataset.close));document.querySelectorAll('[data-add]').forEach(b=>b.onclick=()=>openMaterial(b.dataset.add));
 function clearCanvas(){const c=$('drawing'),ctx=c.getContext('2d');ctx.fillStyle='#fffaf0';ctx.fillRect(0,0,c.width,c.height);drawingDirty=false;drawOld='';drawingReady=true}
 function loadCanvas(data){clearCanvas();if(data){drawingReady=false;const im=new Image();im.onload=()=>{if(drawOld===data){$('drawing').getContext('2d').drawImage(im,0,0,640,360);drawingReady=true}};drawOld=data;im.src=data}}
 const canvas=$('drawing'),ctx=canvas.getContext('2d');let drawing=false;
 function point(e){const r=canvas.getBoundingClientRect();return [(e.clientX-r.left)*canvas.width/r.width,(e.clientY-r.top)*canvas.height/r.height]}
 canvas.onpointerdown=e=>{if(!drawingReady)return;drawing=true;canvas.setPointerCapture(e.pointerId);ctx.strokeStyle='#385340';ctx.lineWidth=4;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(...point(e));ctx.lineTo(...point(e));ctx.stroke();drawingDirty=true};
 canvas.onpointermove=e=>{if(drawing){ctx.lineTo(...point(e));ctx.stroke()}};canvas.onpointerup=canvas.onpointercancel=()=>drawing=false;$('clearDrawing').onclick=clearCanvas;
 function kindChange(){const k=$('kind').value;$('photoBox').hidden=k!=='photo';$('drawBox').hidden=k!=='drawing'}
 $('kind').onchange=kindChange;
 function openMaterial(side,m=null,text='',invitation=null){
  editing=m?.id??null;activeSide=side;photoTicket++;photoData=m?.kind==='photo'?m.image:'';$('materialError').textContent='';$('photo').value='';$('imageInfo').textContent=photoData?'Stored display copy retained.':'';drawingDirty=false;loadCanvas(m?.kind==='drawing'?m.image:'');
  $('materialSide').textContent=side==='today'?'Today · encountered':'Tomorrow · prospective';$('materialHeading').textContent=m?'Edit your scrap':side==='today'?'Preserve a moment':'Place a material';$('kind').value=m?.kind??'note';$('kind').disabled=!!m;kindChange();$('materialText').value=m?.text??text;
  fillSelect($('voice'),book.voices.map(v=>[v.id,v.name]));$('voice').value=m?.voice??book.voices[0].id;
  $('encounterBox').hidden=side!=='today';fillSelect($('invLink'),[['','Independent encounter'],...book.invitations.filter(i=>i.status==='accepted'||i.id===m?.invitation).map(i=>[i.id,i.text.slice(0,90)])]);$('invLink').value=m?.invitation??invitation??'';
  fillSelect($('replyLink'),[['','No reply link'],...book.materials.filter(x=>x.spread===spread&&x.side===side&&x.id!==editing).map(x=>[x.id,book.voices.find(v=>v.id===x.voice).name+': '+(x.text||x.kind).slice(0,70)])]);$('replyLink').value=m?.replyTo??'';
  const n=book.materials.filter(x=>x.spread===spread&&x.side===side).length;
  $('width').value=m?.w??65;$('rotation').value=m?.rotation??0;$('posX').value=m?.x??8+(n%3)*13;$('posY').value=m?.y??5+(n%5)*15;$('color').value=m?.color??(side==='today'?'sage':'cream');$('removeMaterial').hidden=!m;openDialog('materialDialog')
 }
 $('photo').onchange=async()=>{const ticket=++photoTicket;const f=$('photo').files[0];if(!f)return;photoData='';$('imageInfo').textContent='Preparing private display copy…';try{if(f.size>25e6)throw Error('Choose an image smaller than 25 MB.');if(!['image/jpeg','image/png','image/webp','image/gif'].includes(f.type))throw Error('Choose a JPEG, PNG, WebP or GIF photo.');const bm=await createImageBitmap(f);const factor=Math.min(1,950/Math.max(bm.width,bm.height));const c=document.createElement('canvas');c.width=Math.max(1,Math.round(bm.width*factor));c.height=Math.max(1,Math.round(bm.height*factor));const x=c.getContext('2d');x.fillStyle='#fffaf0';x.fillRect(0,0,c.width,c.height);x.drawImage(bm,0,0,c.width,c.height);bm.close();if(ticket!==photoTicket)return;photoData=c.toDataURL('image/jpeg',.75);if(photoData.length>800000)throw Error('Display copy too large. Choose another photo.');$('imageInfo').textContent='Ready · resized, metadata removed; original unchanged.'}catch(e){if(ticket!==photoTicket)return;photoData='';$('imageInfo').textContent=e.message}};
 $('materialForm').onsubmit=e=>{e.preventDefault();
  try{const kind=$('kind').value,text=$('materialText').value,voice=$('voice').value,old=book.materials.find(m=>m.id===editing);
   const picture=kind==='photo'?photoData:kind==='drawing'?(drawingDirty?canvas.toDataURL('image/png'):drawOld):'';
   const link=activeSide==='today'?$('invLink').value||null:null;
   if(!picture&&kind!=='note')throw Error('Choose a photo or draw something first.');
   if(kind==='note'&&!text.trim())throw Error('Write something first, or leave the page blank.');
   change(b=>{
    let m=old?b.materials.find(x=>x.id===editing):W.makeMaterial(b,spread,activeSide,kind,voice,text,picture,link);
    Object.assign(m,{voice,text,image:picture,invitation:link,replyTo:$('replyLink').value||null,w:Number($('width').value),rotation:Number($('rotation').value),x:Number($('posX').value),y:Number($('posY').value),color:$('color').value});
    if(!old)b.materials.push(m)
   })&&closeDialog('materialDialog')
  }catch(e){$('materialError').textContent=e.message}
 };
 $('removeMaterial').onclick=()=>{if(editing&&confirm('Remove this scrap from the book? This does not modify any original photo.')){if(change(b=>{b.materials=b.materials.filter(m=>m.id!==editing);b.materials.forEach(m=>{if(m.replyTo===editing)m.replyTo=null})}))closeDialog('materialDialog')}};
 $('landingDemo').onclick=()=>{if(book&&!confirmReplace())return;const b=W.createBook('A little fictional afternoon',4,W.seeds[0]);b.voices[0].name='Mira';b.voices[1].name='Sol';b.invitations=W.deal(b,0,'fictional-window-001','2026-12-27T12:00:00Z');b.invitations[0].status='accepted';
  const a=W.makeMaterial(b,0,'tomorrow','note',b.voices[0].id,'A word for the weather inside?');a.x=7;a.y=8;a.rotation=-4;a.color='cream';b.materials.push(a);
  const c=W.makeMaterial(b,0,'tomorrow','note',b.voices[1].id,'What if we make a small dictionary of things nobody has named?');c.x=28;c.y=48;c.w=65;c.rotation=3;c.color='rose';b.materials.push(c);
  const d=W.makeMaterial(b,0,'today','note',b.voices[0].id,'mosslight\n\nThe green color a window gets after rain.','',b.invitations[0].id);d.x=9;d.y=12;d.rotation=-3;d.color='sage';b.materials.push(d);
  const f=W.makeMaterial(b,0,'today','note',b.voices[1].id,'puddlemoon\n\nA little piece of sky you can step around.');f.x=26;f.y=51;f.rotation=4;f.color='blue';f.replyTo=d.id;b.materials.push(f);spread=0;commit(b);status('Fictional sample only · not a record of real life. Saved on this device.')};
window.WSBook={current:()=>book,spread:()=>spread,status,download,addVoice:name=>{if(typeof name!=='string'||!name.trim()||name.length>60)return false;return change(b=>b.voices.push({id:W.uuid(),name:name.trim()}))},openScrap:(text,actor,side='today',kind='note')=>{openMaterial(side,null,text);if(actor)$('voice').value=actor;$('kind').value=kind;kindChange();}};
})();
