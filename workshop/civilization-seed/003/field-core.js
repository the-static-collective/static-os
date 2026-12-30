/* Browser embodiment of the bounded village field planner. No execution of imported code.
   Cross-checked with the original Python planner; not a browser port of the native ledgers. */
(function(root){
'use strict';
const exact=(x,keys)=>x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const must=(ok,msg)=>{if(!ok)throw Error(msg)};
const int=(x,l,h)=>Number.isInteger(x)&&x>=l&&x<=h;
function plan(f){
 must(exact(f,['schema','mode','item','need','lots','capacity','checked_load'])&&f.schema==='village.field/v1'&&['practice','personal'].includes(f.mode),'Check the field card format.');
 must(typeof f.item==='string'&&f.item.trim().length>0&&f.item.length<=80,'Name the matching items.');
 must(int(f.need,1,256)&&int(f.capacity,1,16),'Enter whole numbers: 1–256 needed, 1–16 per trip.');
 must(f.checked_load===true,'Choose and confirm a load you already know you can safely carry.');
 must(Array.isArray(f.lots)&&f.lots.length<=12,'At most twelve groups of items.');
 let ids=new Set(),remaining=f.need;
 const lots=f.lots.map(l=>{
  must(exact(l,['id','quantity','identity','permission','condition'])&&typeof l.id==='string'&&l.id.length>0&&l.id.length<=32&&!ids.has(l.id),'Each group must be distinct.');
  ids.add(l.id);must(int(l.quantity,0,256)&&['checked','unknown'].includes(l.identity)&&['allowed','unknown','denied'].includes(l.permission)&&['usable','unknown','failed'].includes(l.condition),'Check group count and condition.');
  const holds=[['identity','checked'],['permission','allowed'],['condition','usable']].filter(([k,v])=>l[k]!==v).map(([k])=>k);
  const allocated=holds.length?0:Math.min(remaining,l.quantity);remaining-=allocated;
  return {id:l.id,quantity:l.quantity,eligible:holds.length===0,holds,allocated,unallocated:l.quantity-allocated};
 });
 const n=f.need-remaining,batches=[];for(let left=n;left>0;left-=f.capacity)batches.push(Math.min(left,f.capacity));
 must(batches.reduce((a,b)=>a+b,0)===n&&batches.length===Math.ceil(n/f.capacity),'Packing check failed.');
 return {schema:'village.plan-result/v1',mode:f.mode,item:f.item,requested:f.need,planned:n,shortfall:remaining,trips:batches.length,batches,lots,capacity:f.capacity,conserved:lots.every(l=>l.allocated+l.unallocated===l.quantity),status:remaining?(n?'PARTIAL_PROPOSAL':'HOLD_NO_ELIGIBLE_STOCK'):'PROPOSAL_ONLY',actual_moved:null,actual_helpfulness:null,authority:'NONE'};
}
function witness(f,result,actual,helpfulness){
 must(f.mode==='personal','Switch to your own items for an actual-use note.');
 must(JSON.stringify(plan(f))===JSON.stringify(result),'Plan changed. Recalculate before recording.');
 must(int(actual,0,result.planned)&&['helped','not helpful','not tried'].includes(helpfulness),'Record only what actually occurred, or not tried.');
 must(helpfulness!=='not tried'||actual===0,'Not tried cannot claim items moved.');
 return {schema:'village.field-witness/v1',mode:'personal',field:f,proposal:result,report:{actual_moved:actual,helpfulness,status:helpfulness==='not tried'?'NOT_TRIED':'SELF_REPORTED',independent_confirmation:false},at:new Date().toISOString(),authority:'NONE'};
}
const V={plan,witness};if(typeof module!=='undefined')module.exports=V;else root.Village=V;
})(globalThis);
