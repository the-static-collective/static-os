// WINDOWSEED Grammar Garden 002. Native metaCARP handles bounded composition;
// this adapter interprets its text cues as invitations, never as occurrences.
const Garden=(()=>{
 const SCHEMA='windowseed.game/v0', STATE='windowseed.garden/v0', EVENT='windowseed.play-event/v0', PACK='windowseed.book-and-garden/v0';
 const MAX_NODES=120,MAX_SLOTS=64,MAX_DEFS=24,MAX_EVENTS=400,MAX_RUNS=40;
 const TYPES=['WORD','PHRASE','IMAGE','DRAWING','SOUND','OBJECT','MEMORY','QUESTION','EXPERIENCE','GAME','SCORE','UNKNOWN'];
 const OPS={
  OFFER:TYPES,ANSWER:TYPES,ASSOCIATE:['WORD','PHRASE','QUESTION','DRAWING','UNKNOWN'],TRANSFORM:['WORD','PHRASE','DRAWING','IMAGE','SOUND','OBJECT','UNKNOWN'],COMBINE:TYPES,CONTRAST:TYPES,NAME:['WORD','PHRASE','UNKNOWN'],INVITE:['QUESTION','PHRASE','GAME','UNKNOWN'],RETURN:TYPES
 };
 const ROLES=['SELF','OTHER','EITHER'];
 const fail=m=>{throw Error(m)}, req=(x,m)=>{if(!x)fail(m)}, obj=x=>x&&typeof x==='object'&&!Array.isArray(x), exact=(x,keys)=>obj(x)&&Object.keys(x).sort().join('|')===keys.slice().sort().join('|'),
 str=(x,max)=>typeof x==='string'&&x.length<=max, non=(x,max)=>str(x,max)&&!!x.trim(), n=(x,min,max)=>Number.isInteger(x)&&x>=min&&x<=max,
 name=x=>typeof x==='string'&&/^[a-z][a-z0-9-]{0,39}$/.test(x), validId=x=>non(x,100), copy=x=>JSON.parse(JSON.stringify(x)), id=()=>W.uuid(), now=()=>new Date().toISOString(),
 canon=x=>Array.isArray(x)?x.map(canon):obj(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canon(x[k])])):x,
 canonical=x=>JSON.stringify(canon(x)), validDate=x=>str(x,40)&&Number.isFinite(Date.parse(x));
 const slot=(role,op,type,prompt)=>({kind:'slot',role,op,type,prompt}), seq=(...children)=>({kind:'sequence',children}), par=(...children)=>({kind:'parallel',children}),
 ref=name=>({kind:'ref',name}), repeat=(count,body)=>({kind:'repeat',count,body}), rest=()=>({kind:'rest'});
 const make=(title,root,library=[])=>({schema:SCHEMA,title,root,library});
 const word=make('Word Garden',repeat(2,seq(slot('SELF','OFFER','PHRASE','Offer a phrase without deciding what it means.'),slot('OTHER','ASSOCIATE','PHRASE','Offer the first association that comes to mind.'))));
 const echo=make('Image Echo',seq(slot('SELF','OFFER','IMAGE','Choose an image to offer.'),slot('OTHER','ASSOCIATE','WORD','Find a word in response to the image.'),slot('SELF','TRANSFORM','DRAWING','Make, or preserve, a drawing in response.')));
 const combined=make('A word becomes a picture',seq(ref('word-garden'),rest(),ref('image-echo')),[{name:'word-garden',root:word.root},{name:'image-echo',root:echo.root}]);
 function validate(game){
  req(exact(game,['schema','title','root','library'])&&game.schema===SCHEMA&&non(game.title,100)&&Array.isArray(game.library)&&game.library.length<=MAX_DEFS,'Invalid game contract.');
  req(JSON.stringify(game).length<=45000,'Game text exceeds 45,000 characters.');
  const lookup=new Map();for(const d of game.library){req(exact(d,['name','root'])&&name(d.name)&&!lookup.has(d.name),'Invalid or duplicate named instrument.');lookup.set(d.name,d.root)}
  let nodes=0;
  function inspect(x,depth){
   req(++nodes<=MAX_NODES&&depth<=8&&obj(x),'Too many nodes or too deep.');
   switch(x.kind){
    case 'slot': req(exact(x,['kind','role','op','type','prompt'])&&ROLES.includes(x.role)&&Object.hasOwn(OPS,x.op)&&OPS[x.op].includes(x.type)&&non(x.prompt,500),'Unsupported operation, role, material or invitation.');break;
    case 'rest':req(exact(x,['kind']),'Invalid rest.');break;
    case 'sequence':case 'parallel':req(exact(x,['kind','children'])&&Array.isArray(x.children)&&n(x.children.length,1,8),'Composition needs 1–8 children.');x.children.forEach(c=>inspect(c,depth+1));break;
    case 'repeat':req(exact(x,['kind','count','body'])&&n(x.count,1,4),'Repeat must be 1–4.');inspect(x.body,depth+1);break;
    case 'ref':req(exact(x,['kind','name'])&&name(x.name)&&lookup.has(x.name),'Unknown named instrument.');break;
    default:fail('Unknown executable expression; hold as data.');
   }
  }
  inspect(game.root,0);for(const d of game.library)inspect(d.root,0);
  const used=new Set();let visits=0;
  function walk(x,stack,depth){
   req(++visits<=2048&&depth<=12,'Expanded nesting limit.');if(x.kind==='ref'){req(!stack.includes(x.name),'Circular named instrument.');used.add(x.name);walk(lookup.get(x.name),stack.concat(x.name),depth+1)}
   if(x.children)x.children.forEach(c=>walk(c,stack,depth+1));if(x.body)walk(x.body,stack,depth+1)
  }
  walk(game.root,[],0);for(const [key,root] of lookup)walk(root,[key],0);
  // Reject unreachable definitions: the clean carrier contains only its dependency closure.
  const reachable=new Set();function visit(x){if(x.kind==='ref'&&!reachable.has(x.name)){reachable.add(x.name);visit(lookup.get(x.name))}if(x.children)x.children.forEach(visit);if(x.body)visit(x.body)}
  visit(game.root);req(reachable.size===lookup.size,'Unused dependency must be removed.');
  return copy(game);
 }
 function lower(game){
  const g=validate(game), library=new Map(g.library.map(d=>[d.name,d.root])), instr={}, named=new Map();let index=0;
  const newName=()=> 'node-'+(++index);
  // Native compiler receives actual bounded nested scores. Every branch is a unique
  // named instrument; same-time slots are distinct and retain native ancestry paths.
  function makeInstrument(node){
   if(node.kind==='ref'){
    if(named.has(node.name))return named.get(node.name);
    const key=newName();named.set(node.name,key);instr[key]=score(library.get(node.name));return key;
   }
   const key=newName();instr[key]=score(node);return key;
  }
  const step=(voices,repeat=1)=>({ticks:1,repeat,voices});
  function score(node){
   if(node.kind==='slot')return [step([{id:'text',cue:JSON.stringify(node)}])];
   if(node.kind==='rest')return [step([])];
   if(node.kind==='repeat')return [step([{id:makeInstrument(node.body)}],node.count)];
   if(node.kind==='ref')return [step([{id:makeInstrument(node)}])];
   // Wrap repeated references in distinct instruments in parallel chords.
   const children=node.children.map(child=>{const key=newName();instr[key]=score(child);return {id:key}});
   return node.kind==='parallel'?[step(children)]:children.map(c=>step([c]));
  }
  const root=score(g.root);return {root,instr};
 }
 function compile(game){
  const {root,instr}=lower(game);const native=MetaCARP.compile(root,instr);
  req(native.events.length>0&&native.events.length<=MAX_SLOTS&&native.ticks<=128,'Too many expanded invitations or rests.');
  return {schema:'windowseed.grammar/v0',authority:'none',nativeTicks:native.ticks,slots:native.events.map((x,i)=>({id:'slot-'+String(i+1).padStart(3,'0'),at:x.at,path:x.path,expr:x.kind==='rest'?rest():JSON.parse(x.cue)}))};
 }
 function closure(root,library){
  const all=new Map(library.map(x=>[x.name,x.root])), seen=new Set();
  function walk(x){if(x.kind==='ref'&&!seen.has(x.name)){req(all.has(x.name),'Missing nested game.');seen.add(x.name);walk(all.get(x.name))}if(x.children)x.children.forEach(walk);if(x.body)walk(x.body)}
  walk(root);return library.filter(x=>seen.has(x.name)).map(copy)
 }
 function freeze(game,instrumentName){
  const valid=validate(game);req(name(instrumentName)&&!valid.library.some(x=>x.name===instrumentName),'Choose an unused lowercase instrument name.');
  const lowered=lower(valid);const named='frozen-'+instrumentName;
  req(named.length<=40,'Frozen name is too long.');
  const native=MetaCARP.freeze(named,lowered.root,lowered.instr);
  const check=MetaCARP.compile([{ticks:1,voices:[{id:named}]}],native);
  req(check.events.length===compile(valid).slots.length,'Native frozen composition diverged.');
  const result={name:instrumentName,root:copy(valid.root),library:copy(valid.library)};
  compile(make(valid.title,ref(instrumentName),[...result.library,{name:instrumentName,root:result.root}]));
  return result;
 }
 function newGarden(book){return {schema:STATE,bookId:book.id,versions:[],frozen:[],runs:[],held:[]}}
 function addVersion(s,game,parent=null){
  compile(game);req(s.versions.length<60,'Version shelf full.');if(parent)req(s.versions.some(v=>v.id===parent),'Unknown parent version.');
  const v={id:id(),parent,game:copy(game),at:now()};s.versions.push(v);return v;
 }
 function addFrozen(s,versionId,instrumentName,author){
  req(validId(author)&&s.frozen.length<MAX_DEFS,'Choose an author or reduce the shelf.');const v=s.versions.find(x=>x.id===versionId);req(v,'Unknown source version.');req(!s.frozen.some(x=>x.name===instrumentName),'Name already frozen.');
  const f={...freeze(v.game,instrumentName),source:versionId,author,at:now()};s.frozen.push(f);return f;
 }
 function startRun(s,version,actors,branch=null){
  const v=s.versions.find(x=>x.id===version);req(v&&s.runs.length<MAX_RUNS,'Version missing or run shelf full.');
  req(exact(actors,['SELF','OTHER'])&&validId(actors.SELF)&&validId(actors.OTHER)&&actors.SELF!==actors.OTHER,'Choose two distinct voices.');
  if(branch){const main=s.runs.find(r=>r.id===branch.run);req(main&&main.version===version&&main.events.some(e=>e.id===branch.event&&e.action==='contribute'),'Branch must connect to a preserved contribution in this version.')}
  const run={id:id(),version,actors:copy(actors),branch:branch?copy(branch):null,events:[]};s.runs.push(run);return run;
 }
 const consuming=['contribute','decline','pass'];
 function project(s,run,book){
  const v=s.versions.find(x=>x.id===run.version);req(v,'Run version absent.');const plan=compile(v.game);const actors=copy(run.actors),consumed=new Set(),dispositions={},eventsSeen=new Set();let paused=false,stopped=false;
  const frontier=()=>{if(stopped||paused)return [];const pending=plan.slots.filter(m=>!consumed.has(m.id));return pending.length?pending.filter(m=>m.at===pending[0].at):[]};
  const voiceExists=actor=>book.voices.some(a=>a.id===actor);
  req(voiceExists(actors.SELF)&&voiceExists(actors.OTHER)&&actors.SELF!==actors.OTHER,'Missing run voice.');
  for(const e of run.events){
   req(exact(e,['schema','id','version','actor','action','slot','content','material','at'])&&e.schema===EVENT&&validId(e.id)&&!eventsSeen.has(e.id)&&e.version===run.version&&[actors.SELF,actors.OTHER].includes(e.actor)&&validDate(e.at)&&str(e.content,2000)&&(e.material===null||validId(e.material)),'Invalid play event.');
   eventsSeen.add(e.id);req(!stopped,'Stopped runs cannot advance.');
   if(e.action==='join'||e.action==='leave'){req(e.slot===null&&e.material===null&&e.content==='','Invalid disposition.');dispositions[e.actor]=e.action==='join'?'accepted':'declined';continue}
   if(['swap','pause','resume','stop'].includes(e.action)){
    req(e.slot===null&&e.material===null&&e.content==='','Invalid control event.');
    req(dispositions[e.actor]==='accepted','Voice has not accepted the game.');
    if(e.action==='swap'){[actors.SELF,actors.OTHER]=[actors.OTHER,actors.SELF]}
    if(e.action==='pause'){req(!paused,'Already resting.');paused=true}
    if(e.action==='resume'){req(paused,'Not resting.');paused=false}
    if(e.action==='stop')stopped=true;continue;
   }
   const match=frontier().find(x=>x.id===e.slot);req(match,'Slot not open.');const expr=match.expr;
   const allowed=expr.kind==='rest'?[actors.SELF,actors.OTHER]:expr.role==='EITHER'?[actors.SELF,actors.OTHER]:[actors[expr.role]];
   req(allowed.includes(e.actor),'This invitation is for another voice.');
   if(e.action==='decline'||e.action==='pass'){req(e.content===''&&e.material===null,'Disposition cannot invent a contribution.');consumed.add(e.slot);continue}
   req(dispositions[e.actor]==='accepted','Voice must separately accept before contributing.');
   if(e.action==='unresolved'){req(non(e.content,2000)||e.material!==null,'Keep an original description or scrap.');continue}
   req(e.action==='contribute'&&expr.kind==='slot','Only a human contribution consumes an expression.');
   if(expr.type==='IMAGE'||expr.type==='DRAWING'){
    req(e.material!==null,'Choose a corresponding scrapbook material.');
    const material=book.materials.find(m=>m.id===e.material);
    // A later removed scrap stays a historical reference; when adding we check actual kind.
    if(material)req(material.kind===(expr.type==='IMAGE'?'photo':'drawing')&&material.voice===e.actor,'Material does not match type or voice.');
   }else if(expr.type==='UNKNOWN'||expr.type==='SOUND'||expr.type==='OBJECT'){fail('This material type is preserved as unresolved in 002.')}
   else req(non(e.content,2000)&&e.material===null,'Text contribution required; use unresolved for other material.');
   consumed.add(e.slot);
  }
  return {plan,frontier:frontier(),actors,dispositions,paused,stopped,complete:consumed.size===plan.slots.length,consumed:consumed.size};
 }
 function append(s,runId,book,data){
  const r=s.runs.find(x=>x.id===runId);req(r&&s.runs.reduce((v,x)=>v+x.events.length,0)<MAX_EVENTS,'Run missing or event shelf full.');
  if(data.material!==null&&data.material!==undefined)req(book.materials.some(m=>m.id===data.material),'Scrap missing.');
  const e={schema:EVENT,id:id(),version:r.version,actor:data.actor,action:data.action,slot:data.slot??null,content:data.content??'',material:data.material??null,at:now()};r.events.push(e);
  try{project(s,r,book)}catch(err){r.events.pop();throw err}return e;
 }
 function validateState(s,book){
  req(exact(s,['schema','bookId','versions','frozen','runs','held'])&&s.schema===STATE&&s.bookId===book.id&&Array.isArray(s.versions)&&s.versions.length<=60&&Array.isArray(s.frozen)&&s.frozen.length<=MAX_DEFS&&Array.isArray(s.runs)&&s.runs.length<=MAX_RUNS&&Array.isArray(s.held)&&s.held.length<=10,'Invalid private garden.');
  const versions=new Set();for(const v of s.versions){req(exact(v,['id','parent','game','at'])&&validId(v.id)&&!versions.has(v.id)&&(v.parent===null||versions.has(v.parent))&&validDate(v.at),'Invalid immutable version history.');compile(v.game);versions.add(v.id)}
  const frozenNames=new Set();for(const f of s.frozen){req(exact(f,['name','root','library','source','author','at'])&&name(f.name)&&!frozenNames.has(f.name)&&versions.has(f.source)&&book.voices.some(v=>v.id===f.author)&&validDate(f.at),'Invalid frozen instrument.');const source=s.versions.find(x=>x.id===f.source);req(canonical({root:f.root,library:f.library})===canonical({root:source.game.root,library:source.game.library}),'Frozen body altered.');compile(make('Frozen check',ref(f.name),[...f.library,{name:f.name,root:f.root}]));frozenNames.add(f.name)}
  const runs=new Set();let count=0;for(const r of s.runs){req(exact(r,['id','version','actors','branch','events'])&&validId(r.id)&&!runs.has(r.id)&&versions.has(r.version)&&exact(r.actors,['SELF','OTHER'])&&Array.isArray(r.events),'Invalid run.');if(r.branch!==null){req(exact(r.branch,['run','event'])&&runs.has(r.branch.run)&&s.runs.find(x=>x.id===r.branch.run).version===r.version&&s.runs.find(x=>x.id===r.branch.run).events.some(e=>e.id===r.branch.event&&e.action==='contribute'),'Invalid branch ancestry.')}count+=r.events.length;req(count<=MAX_EVENTS,'Too many events.');project(s,r,book);runs.add(r.id)}
  req(s.held.every(h=>exact(h,['title','raw','reason','at'])&&non(h.title,120)&&str(h.raw,45000)&&non(h.reason,600)&&validDate(h.at)),'Invalid held data.');
  req(JSON.stringify(s).length<=700000,'Garden is too large for local storage. Export a private book backup.');return copy(s);
 }
 function pack(book,state){return {schema:PACK,book:W.validateBook(book),garden:validateState(state,book)}}
 function unpack(x){if(x?.schema!==PACK)return {book:W.validateBook(x),garden:null};req(exact(x,['schema','book','garden']),'Invalid portable 002 book.');const b=W.validateBook(x.book);return {book:b,garden:validateState(x.garden,b)}}
 return {SCHEMA,STATE,EVENT,PACK,TYPES,OPS,ROLES,MAX_SLOTS,slot,seq,par,ref,repeat,rest,make,word,echo,combined,validate,compile,closure,freeze,newGarden,addVersion,addFrozen,startRun,project,append,validateState,pack,unpack,canonical,copy};
})();
