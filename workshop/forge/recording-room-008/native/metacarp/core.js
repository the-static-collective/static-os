// metaCARP 001 — deterministic, bounded score compiler. No I/O.
(function(root){
const api=(function makeCore(){
 const native=Object.freeze(["tone","visual","text"]);
 const fail=(m)=>{throw new Error(m)};
 const clone=x=>JSON.parse(JSON.stringify(x));
 const int=(x,min,max,label)=>{if(!Number.isInteger(x)||x<min||x>max)fail(label);return x};
 const name=x=>{if(typeof x!=="string"||!/^[a-z][a-z0-9-]{0,39}$/.test(x))fail("invalid instrument name");return x};
 const string=(x,max,label)=>{if(typeof x!=="string"||x.length>max)fail(label);return x};
 function compile(score,instruments={}){
   if(!Array.isArray(score)||!score.length||score.length>128)fail("score must contain 1–128 steps");
   const events=[];let cursor=0,visits=0;
   function walk(steps,start,shift,stack){
     if(!Array.isArray(steps)||!steps.length||steps.length>128||stack.length>8)fail("invalid or too-deep score");
     let at=start;
     for(const step of steps){
       if(++visits>2048||!step||typeof step!=="object")fail("score expansion limit");
       const duration=int(step.ticks,1,32,"invalid duration");
       const repeat=int(step.repeat??1,1,16,"invalid repeat");
       const transpose=int(step.transpose??0,-24,24,"invalid transpose");
       if(!Array.isArray(step.voices)||step.voices.length>8)fail("invalid chord");
       if(new Set(step.voices.map(v=>v.id)).size!==step.voices.length)fail("duplicate instrument in chord");
       for(let i=0;i<repeat;i++){
         let span=duration;
         if(!step.voices.length)events.push({at,ticks:duration,kind:"rest",path:[...stack]});
         for(const v of step.voices){
           const id=name(v.id);
           const path=[...stack,id];
           if(id==="tone"){events.push({at,ticks:duration,kind:id,note:int(v.note+shift+transpose,24,96,"pitch outside playable range"),velocity:int(v.velocity??80,1,100,"invalid velocity"),path});}
           else if(id==="visual"||id==="text"){events.push({at,ticks:duration,kind:id,cue:string(v.cue??"",4000,"cue too long"),path});}
           else{
             if(!Object.prototype.hasOwnProperty.call(instruments,id)||stack.includes(id))fail("unknown or recursive instrument: "+id);
             span=Math.max(span,walk(instruments[id],at,shift+transpose,path)-at);
           }
         }
         at+=span;
         if(at>512||events.length>512)fail("performance exceeds 512 ticks/events");
       }
     }
     return at;
   }
   cursor=walk(score,0,0,[]);
   return {schema:"metacarp/plan/v1",ticks:cursor,events:events.sort((a,b)=>a.at-b.at),authority:{external:false,publication:false}};
 }
 function freeze(id,score,instruments={}){
   name(id);if(native.includes(id)||Object.prototype.hasOwnProperty.call(instruments,id))fail("instrument name taken");
   const next={...clone(instruments),[id]:clone(score)};
   compile([{ticks:1,voices:[{id}]}],next);
   return next;
 }
 function receipt(score,instruments,tempo,performed){
   int(tempo,40,240,"invalid tempo");
   const plan=compile(score,instruments);
   return {schema:"metacarp/receipt/v1",tempo,score:clone(score),instruments:clone(instruments),plan,performed:clone(performed),authority:{external:false,publication:false}};
 }
 return {compile,freeze,receipt};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.MetaCARP=api;
})(typeof globalThis!=="undefined"?globalThis:this);
