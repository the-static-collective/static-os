// Independent fixed-rule counter replay. Deliberate duplication rather than using the planner or engine state transition.
export function witness(actions){
 let day=1,time=4,energy=4,supply=3,materials=8,unmet=0,closed=false,
 stage={pantry:2,shelter:2,commons:0,workshop:0},used=new Set(),operated=new Set();
 const rows=[];
 for(const action of actions){
  if(closed)throw Error('Action after season ended.');
  if(action==='end-day'){
   unmet+=Math.max(0,2-supply);supply=Math.max(0,supply-2);
   if(stage.shelter>=4)operated.add('shelter');
   if(day===6)closed=true;else{day++;time=stage.shelter>=4?5:4;energy=4;used.clear()}
  }else{
   if(time<1)throw Error('No time left.');
   time--;
   if(action==='rest'){if(energy>=4)throw Error('Already recovered.');energy=Math.min(4,energy+2);}
   else{
    if(energy<1)throw Error('No energy left.');energy--;
    const [verb,key]=action.split(':');
    if(verb==='supply'){
     if(!['market','depot','exchange'].includes(key)||used.has(key)||(key==='exchange'?stage.commons<4:day===3||day===4))throw Error('Supply route blocked.');
     const limit=stage.pantry>=4?10:6;if(supply>=limit)throw Error('Reserve full.');
     supply=Math.min(limit,supply+(key==='market'?3:2));used.add(key);if(key==='exchange')operated.add('commons');if(stage.pantry>=4)operated.add('pantry');
    }else if(verb==='recover'&&key==='workshop'){
     if(stage.workshop<4||used.has(key))throw Error('Workshop is not available.');materials+=2;used.add(key);operated.add(key);
    }else if(verb==='advance'&&Object.hasOwn(stage,key)){
     const n=stage[key]+1;
     if(n>6||n===5&&!operated.has(key)||n===6&&(supply<4||materials<1)||(n===3||n===4)&&materials<1||key==='commons'&&n>=3&&stage.pantry<2)throw Error('Infrastructure gate failed.');
     if([3,4,6].includes(n))materials--;if(n===6)supply--;stage[key]=n;
    }else throw Error('Unknown action.');
   }
  }
  if(time<0||energy<0||supply<0||materials<0)throw Error('Impossible resource balance.');
  rows.push({day,time,energy,supply,materials,unmet,closed,stages:{...stage}});
 }
 return {status:'INDEPENDENT_REPLAY_PASS',receipt:{day,time,energy,supply,materials,unmet,closed,stages:stage},checkedTurns:rows.length,steps:rows}
}
