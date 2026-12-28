// WINDOWSEED 003 — a quiet access layer. No second grammar, event log, or book format.
(()=>{
 const $=id=>document.getElementById(id), E=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x};
 const B=(text,fn,cls,id)=>{const x=E('button',text,cls);x.type='button';if(id)x.id=id;x.onclick=()=>{try{error('');fn()}catch(e){error(e.message)}};return x};
 const error=t=>{$('porchError').textContent=t};
 const root=$('porchBody'),dialog=$('porchDialog');
 let runId=null,slotId=null,actorId=null,bookId=null,setupGame=null,setupVersion=null,lastEvent=null;
 const plainTypes={PHRASE:'Write a phrase',WORD:'Write a word',QUESTION:'Ask a question',IMAGE:'Show a photograph',DRAWING:'Draw something',MEMORY:'Tell a memory',EXPERIENCE:'Describe a moment',UNKNOWN:'Bring something unexpected'};
 const get=()=>GardenDesk.snapshot();
 function resetBody(title,lead){root.replaceChildren(E('h2',title));if(lead)root.append(E('p',lead,'lead'));error('')}
 function row(...elements){const d=E('div',undefined,'porch-bottom');d.append(...elements);return d}
 function card(title,subtitle,fn,id){const x=B('',fn,'porch-option',id);x.append(E('strong',title),E('span',subtitle));return x}
 function opts(id,options,initial){const sel=E('select');sel.id=id;for(const [v,t] of options){const o=E('option',t);o.value=v;sel.append(o)}if(initial!==undefined)sel.value=initial;return sel}
 function labeled(id,title,field){const d=E('div');let label=E('label',title);label.htmlFor=id;d.append(label,field);return d}
 function voiceName(book,id){return book.voices.find(x=>x.id===id)?.name||'Unknown voice'}
 function open(){if(!dialog.open)dialog.showModal()}
 function close(){if(dialog.open)dialog.close()}
 function findRun(s,id){return s.garden.runs.find(r=>r.id===id)}
 function openRun(s){return s.garden.runs.slice().reverse().find(r=>{const p=Garden.project(s.garden,r,s.book);return !p.stopped&&!p.complete})}
 function refresh(){
  const b=WSBook.current();if(!b)return;
  if(bookId!==b.id){bookId=b.id;runId=null;slotId=null;actorId=null;lastEvent=null}
  try{let s=get(),r=openRun(s);$('porchPlay').textContent=r?'Return to our game':'Let’s play a little';$('porchGreeting').textContent=r?'There’s a little game waiting.':'What feels good today?';$('porchResumeText').textContent=r?'Pick up where you left off, or leave the page quiet.':'Make something together, keep a little moment, or leave it blank.'}catch(e){$('porchPlay').textContent='Open our book';$('porchResumeText').textContent='A saved game needs attention. Your scrapbook remains available.'}
 }
 const oldChanged=GardenDesk.bookChanged;GardenDesk.bookChanged=b=>{oldChanged(b);refresh()};
 const oldRestore=GardenDesk.restore;GardenDesk.restore=(s,b)=>{oldRestore(s,b);refresh()};
 $('bookToolsToggle').onclick=()=>{const hide=$('workspace').classList.toggle('quiet-mode');$('bookToolsToggle').textContent=hide?'More book tools':'Hide book tools';$('bookToolsToggle').setAttribute('aria-expanded',String(!hide))};
 $('porchClose').onclick=()=>{close();refresh()};
 $('porchPlay').onclick=()=>{try{open();const s=get();const r=openRun(s);if(r){runId=r.id;slotId=null;actorId=null;showTurn()}else menu()}catch(e){error(e.message)}};
 function momentMenu(side){
  open();resetBody(side==='today'?'What would you like to keep?':'What might tomorrow hold?',side==='today'?'Only what you want. Nothing needs to be recorded.':'A thought, an invitation, or something that has not happened yet.');
  const box=E('div',undefined,'porch-menu');for(const [title,description,kind] of [['A few words','A thought, conversation, list or private joke.','note'],['A photograph','Choose one you already have permission to keep.','photo'],['A little drawing','A sketch, a shape, a mark.','drawing']])box.append(card(title,description,()=>{close();WSBook.openScrap('',null,side,kind)},'moment-'+kind));
  root.append(box,row(B('Leave the page empty',close,'quiet')));
 }
 $('porchMoment').onclick=()=>momentMenu('today');$('porchInvite').onclick=()=>momentMenu('tomorrow');
 function menu(){
  open();const s=get();resetBody('What shall we play?','There is no right answer. Pick something that feels inviting.');
  const box=E('div',undefined,'porch-menu');box.append(card('Trade words','One person begins. The other answers with the first thing that comes to mind.',()=>setup(Garden.word),'chooseWords'),card('A picture becomes a word','Share a photograph, find a word, and answer with a drawing.',()=>setup(Garden.echo),'choosePictures'),card('Make up our own game','Two little invitations. Give them a name, then see where they lead.',ownGame,'chooseOwn'),card('Just sit here','A quiet page, without rules or tasks.',()=>{close();refresh()},'chooseQuiet'));root.append(box,row(B('Someone gave us a game',()=>$('porchGameFile').click(),'quiet','porchReceive')));
  if(s.garden.versions.length){const details=E('details');details.append(E('summary','Games we’ve already made'));const list=E('div',undefined,'porch-menu');for(const v of s.garden.versions)list.append(card(v.game.title,'Open a fresh play from this saved game.',()=>setup(v.game,v.id)));details.append(list);root.append(details)}
  if(s.garden.runs.length){const d=E('details');d.append(E('summary','Earlier games and unfinished moments'));for(const r of s.garden.runs.slice().reverse()){const v=s.garden.versions.find(x=>x.id===r.version);const p=Garden.project(s.garden,r,s.book);d.append(row(B(v.game.title+' · '+(p.stopped?'stopped':p.complete?'finished':p.paused?'resting':'waiting'),()=>{runId=r.id;slotId=null;actorId=null;showTurn()})))}root.append(d)}
 }
 $('porchGameFile').onchange=async()=>{
  const f=$('porchGameFile').files[0];if(!f)return;
  try{if(f.size>65000)throw Error('This game file is too large.');const raw=await f.text();
   try{const game=Garden.validate(JSON.parse(raw)),plan=GardenDesk.preview(game);resetBody('Someone left a game for us.','Choose whether to keep the invitation. No one has agreed to play it yet.');root.append(E('h3',game.title));const slips=E('div',undefined,'porch-note');for(const x of plan.slots)slips.append(E('p',x.expr.kind==='rest'?'A quiet rest.':x.expr.prompt));root.append(slips,row(B('Keep this game',()=>{const v=GardenDesk.receive(game);setup(v.game,v.id)},'primary','porchKeepGame'),B('Leave it',menu,'quiet')))}
   catch(e){resetBody('This game is still a mystery.','We do not know how to play this yet. You can keep the original words without turning them into an executable rule.');root.append(E('p',e.message,'porch-soft'),row(B('Keep the unopened note',()=>{GardenDesk.holdReceived(f.name,raw,e.message);menu()},'','porchHoldGame'),B('Leave it',menu,'quiet')))}
  }catch(e){error(e.message)}finally{$('porchGameFile').value=''}
 };
 function ownGame(){
  resetBody('Make a little game','Write two things you would enjoy offering each other. Leave the exact responses up to the people who play.');
  const title=E('input');title.id='ownTitle';title.maxLength=100;title.placeholder='A name for this game';
  const p1=E('textarea');p1.id='ownPrompt1';p1.maxLength=500;p1.placeholder='First, you could…';
  const p2=E('textarea');p2.id='ownPrompt2';p2.maxLength=500;p2.placeholder='Then, the other person could…';
  const a=opts('ownMaterial1',Object.entries(plainTypes),'PHRASE'),b=opts('ownMaterial2',Object.entries(plainTypes),'PHRASE');
  root.append(labeled('ownTitle','What shall we call it?',title),labeled(a.id,'The first person might',a),labeled(p1.id,'Their invitation',p1),labeled(b.id,'The other person might',b),labeled(p2.id,'Their invitation',p2));
  const more=E('details');more.append(E('summary','A little twist'));const times=opts('ownRounds',[['1','Once'],['2','Twice'],['3','Three times'],['4','Four times']],'1'),simultaneous=opts('ownGeometry',[['sequence','One after the other'],['parallel','Both at once']],'sequence');more.append(labeled(times.id,'How often?',times),labeled(simultaneous.id,'How do we take turns?',simultaneous));root.append(more);
  root.append(row(B('Let’s try it',()=>{const name=title.value.trim(),one=p1.value.trim(),two=p2.value.trim();if(!name||!one||!two)throw Error('Give the game a name and two invitations.');const first=Garden.slot('SELF','OFFER',a.value,one),second=Garden.slot('OTHER','ANSWER',b.value,two);let expr=simultaneous.value==='parallel'?Garden.par(first,second):Garden.seq(first,second);if(Number(times.value)>1)expr=Garden.repeat(Number(times.value),expr);const game=Garden.make(name,expr);GardenDesk.preview(game);setup(game)},'primary','ownContinue'),B('Back',menu,'quiet')));
 }
 function setup(game,version=null,previous=null){
  setupGame=Garden.copy(game);setupVersion=version;
  const {book}=get();resetBody(game.title,'Who is here? Each person will decide whether to join when their invitation arrives.');
  const names=book.voices.map(v=>[v.id,v.name]),a=opts('porchFirst',names,previous?.SELF??names[0]?.[0]),b=opts('porchOther',names,previous?.OTHER??names[1]?.[0]);
  const pair=E('div',undefined,'porch-names');pair.append(labeled(a.id,'First person',a),labeled(b.id,'Other person',b));root.append(pair);
  root.append(row(B('Add a name',()=>{const name=prompt('What would this person like to be called in the book?');if(name&&name.trim()){if(!WSBook.addVoice(name))throw Error('Could not add that name.');setup(game,version,{SELF:a.value,OTHER:b.value})}},'quiet'),B('Open our game',()=>{if(a.value===b.value)throw Error('Choose two different voices.');const r=setupVersion?GardenDesk.beginVersion(setupVersion,{SELF:a.value,OTHER:b.value}):GardenDesk.begin(setupGame,{SELF:a.value,OTHER:b.value});runId=r.id;slotId=null;actorId=null;lastEvent=null;refresh();showTurn()},'primary','porchBegin'),B('Back',menu,'quiet')));
 }
 function act(action,actor,slot=null,content='',material=null){const e=GardenDesk.record(runId,{action,actor,slot,content,material});if(action==='contribute')lastEvent=e.id;refresh();showTurn();return e}
 function history(s,r){
  const contrib=r.events.filter(e=>e.action==='contribute'||e.action==='unresolved');if(!contrib.length)return;
  const d=E('details',undefined,'porch-history');d.append(E('summary','Our words and moments ('+contrib.length+')'));
  for(const e of contrib){const line=E('div',undefined,'porch-note');line.append(E('div',voiceName(s.book,e.actor)+(e.action==='unresolved'?' · left open':''),'eyebrow'));if(e.content)line.append(E('p',e.content));if(e.material){const m=s.book.materials.find(m=>m.id===e.material);line.append(E('p',m?m.kind+' · '+(m.text||'already on a page'):'Earlier scrap no longer here.'))}if(e.action==='contribute'&&e.content)line.append(B('Put these words in the book',()=>{close();WSBook.openScrap(e.content,e.actor,'today','note')},'quiet'));d.append(line)}root.append(d)
 }
 function showTurn(){
  const s=get(),r=findRun(s,runId);if(!r)return menu();const v=s.garden.versions.find(x=>x.id===r.version),p=Garden.project(s.garden,r,s.book);
  if(p.stopped||p.complete){resetBody(p.stopped?'A good place to stop.':'That was our little game.','Keep what you like. Leave the rest. The book is still yours.');history(s,r);root.append(row(B('Another little game',menu,'primary'),B('Share just the game',()=>share(v.game),'quiet'),B('Back to the book',()=>{close();refresh()},'quiet')));return}
  if(p.paused){resetBody('A little rest','Nothing is lost while you wait.');const accepted=[p.actors.SELF,p.actors.OTHER].filter(x=>p.dispositions[x]==='accepted');if(accepted.length){const choice=opts('restVoice',accepted.map(x=>[x,voiceName(s.book,x)]));root.append(labeled('restVoice','Who is returning?',choice),row(B('Come back to it',()=>act('resume',choice.value),'primary','porchResume')))}root.append(row(B('Leave it for later',()=>{close();refresh()},'quiet'),B('Choose another game',menu,'quiet')));history(s,r);return}
  if(!p.frontier.some(x=>x.id===slotId)){slotId=p.frontier[0]?.id??null;actorId=null}
  const current=p.frontier.find(x=>x.id===slotId);if(!current){resetBody('An open page','No invitation is asking for anything right now.');root.append(row(B('Back to book',close,'primary')));return}
  const expr=current.expr,allowed=expr.kind==='rest'||expr.role==='EITHER'?[p.actors.SELF,p.actors.OTHER]:[p.actors[expr.role]];
  if(!allowed.includes(actorId))actorId=allowed.length===1?allowed[0]:null;
  resetBody(v.game.title,'A little invitation, not an assignment.');
  if(p.frontier.length>1){const alternatives=opts('openInvites',p.frontier.map(x=>[x.id,x.expr.kind==='rest'?'A little rest':x.expr.prompt]),slotId);alternatives.onchange=()=>{slotId=alternatives.value;actorId=null;showTurn()};root.append(labeled('openInvites','Two things are open; choose either.',alternatives))}
  const slip=E('div',undefined,'porch-slip');slip.append(E('div',actorId?'A little note for '+voiceName(s.book,actorId):'A note for either person','eyebrow'),E('h3',expr.kind==='rest'?'Make room for a little quiet.':expr.prompt));root.append(slip);
  if(!actorId){root.append(E('p','Who feels like taking this one?','porch-voice'),row(...allowed.map(x=>B(voiceName(s.book,x),()=>{actorId=x;showTurn()},'primary'))));history(s,r);return}
  const who=voiceName(s.book,actorId);
  const previous=r.events.slice().reverse().find(e=>e.action==='contribute');
  if(previous){const note=E('div',undefined,'porch-note');note.append(E('div',voiceName(s.book,previous.actor)+' offered','eyebrow'));
   if(previous.material){const m=s.book.materials.find(x=>x.id===previous.material);if(m?.image){const image=E('img');image.src=m.image;image.alt=m.text||m.kind+' from the book';image.className='porch-echo';note.append(image)}else note.append(E('p','An earlier scrap is no longer on this page.','small muted'))}
   if(previous.content){note.append(E('p',previous.content),B('Put those words on a page',()=>{close();WSBook.openScrap(previous.content,previous.actor,'today','note')},'quiet','porchPinLast'))}root.append(note)
  }
  if(p.dispositions[actorId]!=='accepted'){
   root.append(E('p',who+', would you like to play?','porch-voice'),row(B('Yes, I’m in',()=>act('join',actorId),'primary','porchJoin'),B('Not this one',()=>{if(p.dispositions[actorId]!=='declined')GardenDesk.record(runId,{actor:actorId,action:'leave'});act('decline',actorId,slotId)},'','porchNo'),B('Leave it for later',()=>{close();refresh()},'quiet')))
  }else if(expr.kind==='rest'){
   root.append(row(B('Take a breath',()=>act('pause',actorId),'primary','porchRest'),B('Ready for the next thing',()=>act('pass',actorId,slotId),'','porchNextRest')))
  }else{
   const type=expr.type,photo=type==='IMAGE'||type==='DRAWING',unsupported=['UNKNOWN','SOUND','OBJECT'].includes(type),text=E('textarea');text.id='porchResponse';text.maxLength=2000;text.placeholder=photo?'A few words if you like…':unsupported?'Describe whatever you found…':'Write whatever comes to mind…';let material;
   if(photo){
    const kind=type==='IMAGE'?'photo':'drawing',matches=s.book.materials.filter(m=>m.kind===kind&&m.voice===actorId);
    material=opts('porchMaterial',[['','Choose a '+kind+' already in the book'],...matches.map(m=>[m.id,m.text||'Untitled '+kind])],'');root.append(labeled(material.id,'Choose something of yours',material));
    root.append(row(B(type==='IMAGE'?'Add a photograph to the book':'Make a drawing in the book',()=>{const activeActor=actorId,activeKind=kind;close();$('materialDialog').addEventListener('close',()=>{open();showTurn()},{once:true});WSBook.openScrap('',activeActor,'today',activeKind)},'primary','porchAddScrap')))
   }
   root.append(labeled(text.id,photo?'An optional caption':unsupported?'What did you bring?':who+' · your words',text));
   root.append(row(B(unsupported?'Keep it open':'That’s my contribution',()=>{if(photo&&!material.value)throw Error('Choose a '+(type==='IMAGE'?'photo':'drawing')+' first, or leave it for later.');if(!photo&&!text.value.trim())throw Error('Write something, or leave it blank.');act(unsupported?'unresolved':'contribute',actorId,slotId,text.value,photo?material.value:null)},'primary','porchSubmit'),B('Pass this one',()=>act('pass',actorId,slotId),'','porchPass'),B('Something different',()=>{if(!text.value.trim()&&!(photo&&material.value))throw Error('Describe what you wish to keep, without having to classify it.');act('unresolved',actorId,slotId,text.value,photo?material.value||null:null)},'quiet','porchUnknown')));
  }
  const more=E('details',undefined,'porch-soft');more.append(E('summary','More choices'));
  if(p.dispositions[actorId]==='accepted')more.append(row(B('Rest for now',()=>act('pause',actorId),'','porchPause'),B('Switch places',()=>{const a=actorId;actorId=null;act('swap',a)},''),B('Stop this game',()=>{if(confirm('Stop this play? Its earlier moments will stay.'))act('stop',actorId)},'')));
  more.append(row(B('Choose another game',menu,'quiet'),B('Share just the game',()=>share(v.game),'quiet'),B('Back to the book',()=>{close();refresh()},'quiet')));root.append(more);history(s,r)
 }
 function share(game){
  resetBody('Give someone the game','The rule can travel without your book, photographs, words, or who played.');
  const p=GardenDesk.preview(game),box=E('div',undefined,'porch-note');for(const slot of p.slots){box.append(E('p',slot.expr.kind==='rest'?'A quiet rest.':slot.expr.prompt))}root.append(E('h3',game.title),box,E('p','Review the wording you put into the game. Only the invitations and named rules will travel.','porch-soft'),row(B('Download just the game',()=>{WSBook.download(Garden.validate(game),game.title.replace(/[^a-z0-9]+/gi,'-').slice(0,60)+'.windowseed-game.json');showTurn()},'primary','porchShare'),B('Back',showTurn,'quiet')));
 }
 refresh();
})();
