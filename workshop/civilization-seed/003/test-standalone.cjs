'use strict';
const assert=require('node:assert/strict'), V=require('./field-core.js');
let cases=0;
for(const need of [1,7,13,256]) for(const cap of [1,2,3,16]) for(const qty of [0,4,256]){
 const f={schema:'village.field/v1',mode:'practice',item:'fictional craft packets',need,lots:[
 {id:'good',quantity:qty,identity:'checked',permission:'allowed',condition:'usable'},
 {id:'unknown',quantity:2,identity:'unknown',permission:'allowed',condition:'usable'},
 {id:'denied',quantity:5,identity:'checked',permission:'denied',condition:'usable'},
 {id:'failed',quantity:3,identity:'checked',permission:'allowed',condition:'failed'}
 ],capacity:cap,checked_load:true},p=V.plan(f);
 const n=Math.min(need,qty);
 assert.equal(p.planned,n);assert.equal(p.shortfall,need-n);
 assert.equal(p.trips,Math.ceil(n/cap)); assert.equal(p.batches.reduce((a,b)=>a+b,0),n);
 assert(p.conserved);assert.equal(p.authority,'NONE');assert.equal(p.actual_moved,null);
 assert.deepEqual(p.lots.slice(1).map(x=>x.allocated),[0,0,0]);
 assert.throws(()=>V.plan({...f,checked_load:false}));
 assert.throws(()=>V.plan({...f,lots:[f.lots[0],f.lots[0]]}));
 assert.throws(()=>V.witness(f,p,0,'not tried'));
 const actual={...f,mode:'personal'},r=V.plan(actual);
 assert.throws(()=>V.witness(actual,r,n+1,'helped'));
 assert.throws(()=>V.witness(actual,{...r,planned:999},0,'not tried'));
 const w=V.witness(actual,r,0,'not tried');
 assert.equal(w.report.status,'NOT_TRIED');assert.equal(w.report.independent_confirmation,false);cases++;
}
console.log(cases+' clean-checkout allocation scenarios + negative witness and input controls passed');
