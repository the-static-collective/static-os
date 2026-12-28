/* Reclamation 001 native event core adapted to a generic, private-data-free quest catalog. */
(function(root){
'use strict';
const stages=['Discovered','Understood','Prepared','Installed','Operational','Productive','Regenerative'];
const fields=['Habitation','Provision','Formation','Mobility','Engineering','Culture','Institutions','Land','Restoration'];
const quests=[
['floor','Five-minute floor','Habitation','daily',5,'Vacuum one small area for five minutes.','Empty if needed; return the usable vacuum to its station.'],
['rest','A moment of recovery','Formation','daily',5,'Choose rest, prayer, quiet or a short walk as appropriate.','No performance requirement.'],
].map(([id,title,field,repeat,minutes,action,ready])=>({id,title,field,repeat,minutes,action,ready}));
const tech=[
 {id:'pantry',title:'Provision station',field:'Provision',stage:2,evidence:'Fictional prepared station'},
 {id:'shelter',title:'Common shelter',field:'Habitation',stage:2,evidence:'Fictional prepared shelter'},
 {id:'commons',title:'Local exchange',field:'Institutions',stage:0,evidence:'Fictional discovered opportunity'},
 {id:'workshop',title:'Repair workshop',field:'Engineering',stage:0,evidence:'Fictional discovered opportunity'}
],resources=[],places=[],recipes=[];
const day=(d=new Date())=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const validDay=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&!isNaN(Date.parse(s));
const str=(v,max=500)=>typeof v==='string'&&v.length<=max;
const newState=()=>({schema:1,events:[]});
function project(s,today=day()){
 const p={quests:Object.fromEntries(quests.map(q=>[q.id,{...q}])),tech:Object.fromEntries(tech.map(t=>[t.id,{...t}])),resources:{},focus:null,held:{},done:{},receipts:[],ready:{},orientation:null};
 for(const e of s.events){const d=e.data;switch(e.type){
 case 'add':p.quests[d.id]={...d};break;
 case 'focus':p.focus=d.id;delete p.held[d.id];break;
 case 'hold':p.held[d.id]=d.note;p.focus=null;break;
 case 'release':p.focus=null;break;
 case 'complete':p.done[d.id]=e.day;p.ready[d.id]=d.ready;p.focus=null;delete p.held[d.id];p.receipts.push(e);break;
 case 'resource':p.resources[d.id]={value:d.value,day:e.day,at:e.at};break;
 case 'advance':p.tech[d.id]={...p.tech[d.id],stage:d.stage,evidence:d.note};p.receipts.push(e);break;
 case 'orient':p.orientation={...d,day:e.day};break;
 }}
 p.available=Object.values(p.quests).filter(q=>q.repeat==='repeat'||(q.repeat==='daily'?p.done[q.id]!==today:!p.done[q.id]));p.doors=[];
 if(p.ready.floor===true)p.doors.push({title:'Prepared floor circuit',note:'The last floor run was reported ready. Re-enter without a setup quest.',quest:'floor'});
 return p;
}
function check(s,type,d,today){const p=project(s,today);if(!d||typeof d!=='object')throw Error('Invalid event data');const q=p.quests[d.id];const available=q&&p.available.some(x=>x.id===d.id);const need=(ok,msg)=>{if(!ok)throw Error(msg)};
 switch(type){case 'add':need(str(d.id,100)&&!Object.hasOwn(p.quests,d.id)&&/^custom-[a-z0-9-]+$/.test(d.id)&&str(d.title,100)&&d.title.trim()&&fields.includes(d.field)&&['daily','once','repeat'].includes(d.repeat)&&Number.isInteger(d.minutes)&&d.minutes>=1&&d.minutes<=180&&str(d.action,500)&&d.action.trim()&&str(d.ready,500),'Invalid quest');break;
 case 'focus':need(available&&!p.focus,'Choose an available quest; hold or release the current one first.');break;
 case 'hold':need(q&&p.focus===d.id&&str(d.note,500),'No matching focus or invalid return note');break;
 case 'release':need(q&&p.focus===d.id,'No matching focus');break;
 case 'complete':need(available&&p.focus===d.id&&str(d.note,500)&&d.note.trim()&&typeof d.ready==='boolean','Record an actual result for the focused quest.');break;
 case 'resource':need(resources.some(r=>r.id===d.id)&&str(d.value,100)&&d.value.trim(),'Invalid observation');break;
 case 'advance':need(Object.hasOwn(p.tech,d.id)&&Number.isInteger(d.stage)&&d.stage>=0&&d.stage<stages.length&&d.stage!==p.tech[d.id].stage&&str(d.note,500)&&d.note.trim(),'A changed stage and evidence are required.');break;
 case 'orient':need(['low','steady','ample','unknown'].includes(d.capacity)&&str(d.note,500),'Invalid orientation');break;
 default:throw Error('Unknown event');}
}
function append(s,type,data,today=day(),at=new Date().toISOString()){if(!validDay(today)||!str(at,50)||isNaN(Date.parse(at)))throw Error('Invalid date');check(s,type,data,today);return {schema:1,events:[...s.events,{seq:s.events.length+1,type,day:today,at,data:{...data}}]};}
function validate(raw){if(!raw||raw.schema!==1||!Array.isArray(raw.events)||raw.events.length>20000)throw Error('Invalid save format');let s=newState();for(const e of raw.events){if(!e||e.seq!==s.events.length+1)throw Error('Invalid sequence');s=append(s,e.type,e.data,e.day,e.at);}return s;}

const api={stages,fields,quests,tech,resources,places,recipes,day,newState,project,append,validate};root.SettlementReclamation=api;
})(typeof globalThis!=='undefined'?globalThis:this);

export default globalThis.SettlementReclamation;
