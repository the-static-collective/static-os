'use strict';
let rs=null;let roomBusy=false;
const descriptions={'first-light':'Review photographs, make contact sheets, and keep a private shortlist.','folder-check':'Check a particular folder for exact duplicate bytes or count files. No original is changed.','research':'Search the local Compost index and keep source-linked research.'};
const rEl=(p,t,v)=>{const e=document.createElement(t);if(v!==undefined)e.textContent=v;p.append(e);return e};
function rbutton(p,text,fn){const b=rEl(p,'button',text);b.onclick=fn;return b}
function rSay(v){document.getElementById('rooms-status').textContent=v}
async function roomTask(fn){if(roomBusy)return;roomBusy=true;try{await fn()}catch(e){rSay(e.message)}finally{roomBusy=false}}
async function renderRooms(){
 rs=await api('rooms_status');const root=document.getElementById('rooms');root.replaceChildren();
 for(const [id,r]of Object.entries(rs.rooms)){
  const card=rEl(root,'div');card.className='room-card';const tag=rEl(card,'span',r.state==='ready'?'Admitted · ready':r.state==='held'?'Held · review':r.builds.length?'Checked · not admitted':'Recoverable');tag.className='badge';rEl(card,'h3',r.name);rEl(card,'p',descriptions[id]);
  if(r.launch_url){const a=rEl(card,'a','Open '+r.name);a.href=r.launch_url;a.className='button primary'}
  if(r.state!=='ready')rbutton(card,'Build and check',()=>roomTask(async()=>{rSay('Checking only '+r.name+' against its pinned sources and synthetic native proof…');const v=await api('room_prepare',{app:id,confirm:true});await renderRooms();rSay('Checked '+r.name+' · '+v.bytes+' source bytes. Choose to admit it separately.')}));
  for(const build of r.builds){if(r.active===build.id)continue;const proof=rEl(card,'ul');for(const c of build.proof.checks)rEl(proof,'li',c);rbutton(card,'Admit this checked room',()=>roomTask(async()=>{if(!confirm('Admit this checked instrument to HOME? No original data will be read.'))return;await api('room_activate',{app:id,id:build.id,expected:r.active,confirm:true});await renderRooms();rSay('Room admitted. Open it when ready.')}))}
  if(r.reason)rEl(card,'p',r.reason);
 }
}
renderRooms().catch(e=>rSay(e.message));
