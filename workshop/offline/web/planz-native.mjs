// Pure bounded STRIPS solver from planZ MOTIF-021, extracted without Node-specific packet I/O.
export const ACTIONS=Object.freeze([
 {name:'PIN_SOURCE_OBSERVATIONS',
   pre:['ALEX_PUBLIC_PACKET_PRESENT'],add:['SOURCE_PINS_REVIEWED'],del:[],cost:1},
 {name:'CLASSIFY_SEARCH_LIMITS',
   pre:['SOURCE_PINS_REVIEWED'],add:['COVERAGE_BOUND_DECLARED'],del:[],cost:1},
 {name:'PREPARE_INDEPENDENT_PROBES',
   pre:['COVERAGE_BOUND_DECLARED'],add:['QUESTIONS_PROPOSED'],del:[],cost:2},
 {name:'RECONSIDER_ANCESTRY_ALTERNATIVES',
   pre:['COVERAGE_BOUND_DECLARED'],add:['QUESTIONS_PROPOSED'],del:[],cost:3},
 {name:'RESTRICT_PUBLIC_HANDOFF',
   pre:['COVERAGE_BOUND_DECLARED'],add:['PUBLIC_HANDOFF_HELD'],del:[],cost:1},
 {name:'DESIGN_GRAFT_COMPOSITION',
   pre:['QUESTIONS_PROPOSED','PUBLIC_HANDOFF_HELD'],
   add:['RECIPE_PROPOSED'],del:[],cost:2},
 {name:'TEST_CAPABILITY_SANDBOX',
   pre:['RECIPE_PROPOSED'],add:['CANDIDATE_TESTABLE'],del:[],cost:1},
 {name:'ARCHIVE_REVIEW_RECEIPT',
   pre:['CANDIDATE_TESTABLE'],add:['RECEIPT_READY'],del:[],cost:1}
]);
const INITIAL=['ALEX_PUBLIC_PACKET_PRESENT'];
const GOAL=['CANDIDATE_TESTABLE','RECEIPT_READY'];
const FORBIDDEN=new Set([
 'PRIVATE_CONTENT_PUBLISHED','REAL_SOURCE_INDEPENDENCE_ESTABLISHED',
 'AUTHORITY_GRANTED','DEPLOYED_PRODUCTION','AUTOMATED_EXTERNAL_CONTACT',
 'EVIDENCE_ADMITTED','REAL_HUMAN_CONSENT']);
const sorted=s=>[...s].sort();
const key=s=>sorted(s).join('|');
function checkDomain(actions,initial,goal){
 if(!Array.isArray(actions)||!actions.length||actions.length>20||
    !Array.isArray(initial)||!Array.isArray(goal)||
    initial.length>20||goal.length>20)throw Error('HOLD_BOUNDED_DOMAIN');
 const names=new Set();
 for(const a of actions){
  if(!a||!/^([A-Z]+_?)+$/.test(a.name)||names.has(a.name)||
     !Number.isSafeInteger(a.cost)||a.cost<=0||a.cost>20||
     !['pre','add','del'].every(k=>Array.isArray(a[k])&&
       a[k].every(x=>typeof x==='string'&&/^[A-Z_]+$/.test(x) &&
          !FORBIDDEN.has(x))))
   throw Error('HOLD_UNSAFE_OR_INVALID_ACTION');
  names.add(a.name);
 }
 if([...initial,...goal].some(x=>FORBIDDEN.has(x)||
   !/^[A-Z_]+$/.test(x)))throw Error('HOLD_FORBIDDEN_STATE_OR_GOAL');
}
export function replaySteps(actions,steps,initial=INITIAL){
 checkDomain(actions,initial,GOAL);
 if(!Array.isArray(steps)||steps.length>50)
  throw Error('HOLD_TOO_MANY_STEPS');
 let state=new Set(initial),cost=0,trace=[];
 const allowed=new Map(actions.map(a=>[a.name,a]));
 for(const name of steps){
  const a=allowed.get(name);
  if(!a)throw Error('HOLD_UNKNOWN_CLASSICAL_ACTION');
  if(!a.pre.every(p=>state.has(p)))throw Error('HOLD_FAILED_PRECONDITION');
  for(const p of a.del)state.delete(p);
  for(const p of a.add)state.add(p);
  cost+=a.cost;
  trace.push({action:name,requires:a.pre,
   effects:a.add,after:sorted(state),cumulative_cost:cost,
   executed_external_action:false});
 }
 return {cost,final_facts:sorted(state),trace,
   reached_goal:GOAL.every(g=>state.has(g))};
}
export function solve(actions=ACTIONS,initial=INITIAL,goal=GOAL){
 checkDomain(actions,initial,goal);
 // Uniform-cost graph search (Dijkstra) over finite STRIPS fact sets.
 const queue=[{state:new Set(initial),cost:0,steps:[]}],best=new Map();
 best.set(key(new Set(initial)),0);
 let expanded=0;
 while(queue.length){
  queue.sort((a,b)=>a.cost-b.cost||
    a.steps.join('|').localeCompare(b.steps.join('|')));
  const current=queue.shift();
  const stateKey=key(current.state);
  if(current.cost>best.get(stateKey))continue;
  if(goal.every(x=>current.state.has(x)))
   return {status:'PLAN_FOUND',steps:current.steps,
    cost:current.cost,expanded};
  if(++expanded>4096)throw Error('HOLD_CLASSICAL_SEARCH_BUDGET');
  for(const a of actions){
   if(!a.pre.every(x=>current.state.has(x)))continue;
   const next=new Set(current.state);
   for(const x of a.del)next.delete(x);
   for(const x of a.add)next.add(x);
   const cost=current.cost+a.cost,k=key(next);
   if(!best.has(k)||cost<best.get(k)){
    best.set(k,cost);
    queue.push({state:next,cost,steps:[...current.steps,a.name]});
   }
  }
 }
 return {status:'HOLD_UNREACHABLE_GOAL',steps:[],cost:null,expanded};
}
