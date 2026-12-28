import {collectionPacket,digest} from '/collection-renderer.mjs';
const L=window.CollectionLexicon;
const el=(t,x,c)=>{const n=document.createElement(t);if(x!==undefined)n.textContent=x;if(c)n.className=c;return n};
const add=(p,t,x,c)=>{const n=el(t,x,c);p.append(n);return n};
function save(name,content,type='text/plain'){const a=el('a');a.href=URL.createObjectURL(new Blob([content],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
const labels={'verify-backup':['Did every original make it over?','Extras are fine. Every original must still match.'],'review-changes':['What changed between the folders?','Show added, missing and changed files.']};
export function collectionIntent(g){
 // Bounded explicit grammar. Never reinterpret destructive/negated requests as consent.
 if(/\b(delete|remove|erase|wipe|repair|fix|move|overwrite|replace|upload|send|publish|not|never|without|except|unless|instead|versus|or)\b/i.test(g)||/don['’]t/i.test(g))return null;
 if(/\b(?:verify|check|inspect|test)\b.*\b(?:backups?|back-ups?)\b/i.test(g)||/\b(?:is|was)\b.*\bbackup\b.*\b(?:good|complete|intact)\b/i.test(g))return 'verify-backup';
 if(/\b(?:review|show|find|check|compare)\b.*\b(?:changes|differences|changed)\b/i.test(g)||/\bwhat changed\b/i.test(g)||/\bcompare\b.*\bfolders?\b/i.test(g))return 'review-changes';
 if(/\b(?:copy|backup|back-up)\b/i.test(g)&&/\b(?:check|good|complete|right|verify|intact)\b/i.test(g))return 'ambiguous';
 return null;
}
export function mountCollection(host,{goal,initial,remembered,api,pace,onOther,onNotice}){
 const shell=add(host,'div',undefined,'collection-shell');let selected=null,version=0,worksheet=null,rendered=[],running=false;
 const active=v=>shell.isConnected&&v===version;
 const clear=()=>{++version;shell.replaceChildren();worksheet=null;rendered=[];running=false;return version};
 const button=(p,t,fn,primary=false)=>{const b=add(p,'button',t,primary?'primary':'');b.type='button';b.onclick=async()=>{const v=version;try{await fn()}catch(e){if(active(v))onNotice(e.message,true)}};return b};
 const head=(badge,title,copy)=>{add(shell,'span',badge,'decision');add(shell,'h2',title);if(copy)add(shell,'p',copy)};
 function choose(){clear();selected=null;head('One useful distinction','What would a good copy mean?','Imagine your copy contains every original plus one extra note. The two outcomes below differ.');const cards=add(shell,'div',undefined,'choice-grid');
 for(const id of Object.keys(labels)){const b=button(cards,'',()=>select(id));b.append(el('strong',labels[id][0]),el('span',labels[id][1]),el('span',id==='verify-backup'?'Example: all originals match → pass, even with an extra.':'Example: extra note → listed as a change.'))}
 button(shell,'Neither; something different',onOther);add(shell,'p','This choice affects the result; it does not read any files.','quiet')
 }
 function select(id,recalled=false){
 const v=clear();selected=id;const contract=L.collectionGoal(id);
 head(recalled?'Meaning remembered': 'Definition of done',contract.label,contract.done);
 add(shell,'p','Choosing a meaning does not start a file check.','quiet');
 const inputs=add(shell,'div',undefined,'pair');
 const picker=(p,l)=>{const label=add(p,'label',l),i=add(label,'input');i.type='file';i.multiple=true;i.setAttribute('webkitdirectory','');return i};
 const original=picker(add(inputs,'div'),'Original / reference folder'),copy=picker(add(inputs,'div'),'Copy / current folder');
 let baseline=null,selectionRevision=0;
 const savedLabel=add(shell,'label','Or choose a saved reference receipt / worksheet');const saved=add(savedLabel,'input');saved.type='file';saved.accept='.json';const baselineStatus=add(shell,'p',undefined,'quiet');
 const run=button(shell,'Check the selected folders',async()=>{if((!original.files.length&&!baseline)||!copy.files.length){onNotice('Select a copy and either a reference folder or saved reference.',true);return}await execute(id,Array.from(copy.files),Array.from(original.files),false,v,baseline)},true);
 run.disabled=true;const update=()=>{run.disabled=(!baseline&&!original.files.length)||!copy.files.length||running};
 original.onchange=()=>{++selectionRevision;baseline=null;saved.value='';baselineStatus.textContent='';update()};copy.onchange=update;
 saved.onchange=async()=>{const selection=++selectionRevision;try{baseline=null;update();const f=saved.files[0];if(!f)return;if(f.size>32*1024*1024)throw Error('Saved record is too large');const raw=JSON.parse(await f.text());const candidate=raw.schema==='static.collection-worksheet/v1'?L.readWorksheet(raw).previous:L.readReceipt(raw);if(!active(v)||selection!==selectionRevision)return;if(!candidate)throw Error('No reference manifest in this worksheet');if(candidate.scope!=='files'||candidate.exclude.length)throw Error('Use a full-files receipt with no exclusions for this desk.');baseline=candidate;original.value='';baselineStatus.textContent='Reference from a saved manifest ('+baseline.manifest.length+' files). Original folder is not reread.';update()}catch(e){if(active(v)){baselineStatus.textContent=e.message;update()}}};
 button(shell,'Try a practice copy instead',()=>practice(id));button(shell,'Change what I mean',choose);
 button(shell,'Remember this meaning for next time',async()=>{await api('collection_memory',{goal,choice:id,confirmed:true});if(active(v))onNotice('Remembered only this exact wording and meaning. No files were read.')});
 add(shell,'p','Checks contents with SHA-256, not just file names or sizes. Up to 5,000 matching files, 32 MiB per file and 256 MiB total.','quiet');
 }
 const make=(name,content)=>new File([content],name);
 function practice(id){clear();selected=id;head('Practice / no real files','Which copy is complete?','Each example uses two tiny pretend originals. A has both originals plus one extra note. B has a same-size edit. C is missing a file.');
 const originals=[make('index.txt','one\n'),make('lesson.txt','two\n')];
 const cases=[['A · extra note',[...originals,make('notes.txt','extra\n')]],['B · same-size edit',[originals[0],make('lesson.txt','six\n')]],['C · missing file',[originals[0]]]];
 add(shell,'p','Before checking: which copy preserves every original?');const answer=add(shell,'select');for(const x of ['Choose your prediction','A','B','C']){const o=add(answer,'option',x);o.value=x;}
 button(shell,'Check my prediction',()=>{if(answer.value==='Choose your prediction'){onNotice('Choose A, B or C first.');return}onNotice(answer.value==='A'?'Yes. A retains both originals; the extra is allowed. No restore test has happened.':'Not quite. B changes the original bytes even at the same size; C omits an original. Try A.')});
 for(const [name,files] of cases)button(shell,'Run '+name,()=>execute(id,files,originals,true,version));
 button(shell,'Use my own folders',()=>select(id));button(shell,'Change what I mean',choose)
 }
 async function execute(id,current,reference,synthetic,v,baseline=null){
 if(running||!active(v))return;running=true;onNotice('Checking file contents…');
 try{const plan=L.infer(id==='verify-backup'?'Verify my backup':'Review changes');
 const r=await L.execute(plan,current,reference,'files',async f=>digest(await f.arrayBuffer()),{baseline,onProgress:p=>{if(active(v))onNotice('Checked '+p.done+' of '+p.total+' files…')},yieldControl:()=>new Promise(r=>setTimeout(r,0))});
 if(!active(v))return;const w=L.collectionWorksheet(r.receipt,r.referenceReceipt,id);result(w,synthetic,false,Boolean(baseline));
 }catch(e){if(active(v))onNotice(e.message,true)}finally{if(active(v))running=false}
 }
 function result(w,synthetic,restored=false,baselineUsed=false){
 const v=clear();worksheet=w;selected=w.goal.id;const counts=w.assessment.counts;
 head(restored?'Saved record · not a fresh check':baselineUsed?'Current copy checked against saved reference':synthetic?'Practice result':'Local check result',selected==='verify-backup'?(w.assessment.manifestCriteriaMet?'Every selected original matches.':'This copy is missing or changed.'):'Here is what changed.',selected==='verify-backup'?'Matching selected files does not establish that a restore will work. Extra files are allowed.':'Review the differences; no files are modified.');
 if(baselineUsed)add(shell,'p','The copy was freshly read; the original reference is a historical manifest, not a fresh read.','quiet');
 const cols=add(shell,'div',undefined,'pair');for(const [k,label] of [['missingFromPrimary','Missing originals'],['changed','Changed contents'],['onlyInPrimary','Added files'],['unchanged','Matching files']]){const box=add(cols,'div',undefined,'route');add(box,'strong',label+': '+counts[k]);if(k!=='unchanged')for(const name of w.comparison[k].slice(0,40))add(box,'p',name,'quiet')}
 // Same real inputs, differing definitions; does not reread files or reuse old review marks.
 button(shell,selected==='verify-backup'?'Show what changed instead':'Check whether every original matches instead',()=>result(L.collectionWorksheet(w.current,w.previous,selected==='verify-backup'?'review-changes':'verify-backup'),synthetic,true));
 add(shell,'h3','What to check next');const advice=add(shell,'div');add(advice,'p','Comparing the cost of possible follow-up questions…','quiet');
 const model=L.reasoningCase({...w.current,goal:w.goal},w.previous);
 // A backup's additional files alone cannot invalidate the manifest criterion:
 // no optional question is needed to establish that narrow result.
 if(selected==='verify-backup'&&w.assessment.manifestCriteriaMet){advice.replaceChildren(el('p','No additional question is needed for this manifest match. A separate restore/readability test is still unverified.'))}
 else{
 const c=model.case;c.tests=c.tests.map(t=>({...t,cost:pace==='none'?1.7:pace==='fewer'?t.cost+0.7:t.cost}));
 api('reason',{case:c}).then(d=>{if(!active(v))return;const next=d.receipt.next_probe;advice.replaceChildren(el('p',next&&model.checks[next.id]?model.checks[next.id]:'No optional question is worth its declared cost. Review the actual differences.'));const details=add(advice,'details');add(details,'summary','Why that check?');add(details,'p','MOTIF ranks authored possible explanations, not observed causes.');add(details,'pre',JSON.stringify({category:model.facts.category,policy:model.assumptions.policy,result:d.receipt.result,ranked:d.receipt.ranked_probes},null,2))}).catch(e=>{if(active(v))advice.replaceChildren(el('p','Question selection unavailable: '+e.message))});
 }
 const planner=add(shell,'div',undefined,'route');add(planner,'strong','One useful review');const planning=add(planner,'p','Choosing the next useful review…');const planDetails=add(planner,'details');add(planDetails,'summary','Question design');const planReceipt=add(planDetails,'pre');
 const review=add(shell,'div');add(review,'h3','My review');const status=add(review,'p',undefined,'quiet'),filesBox=add(shell,'div');
 let revision=0;
 const refresh=()=>{revision++;rendered=[];filesBox.replaceChildren();const r=L.worksheetStatus(worksheet);status.textContent=r.reviewed+' of '+r.total+' checks recorded. '+(r.recordedCriteriaSatisfied?'Recorded checklist satisfied; not independent certification.':'Review or manifest criteria still incomplete.');
 const stamp=revision;api('collection_review_plan',{goal:w.goal.id,counts:w.assessment.counts,reviewed:worksheet.checks.filter(c=>c.reviewed).map(c=>c.id),pace}).then(x=>{if(!active(v)||stamp!==revision)return;planning.textContent=x.items.length?(x.items.length>1?'A useful combined check: ':'A useful check: ')+x.items.map(y=>y.label).join(' and ')+'. '+(x.items.length>1?'Record each separately below.':''):x.why;planReceipt.textContent=JSON.stringify(x,null,2)}).catch(e=>{if(active(v)&&stamp===revision)planning.textContent='Review planning unavailable: '+e.message})
 };
 for(const c of worksheet.checks){const label=add(review,'label'),box=add(label,'input');box.type='checkbox';box.checked=c.reviewed;label.append(document.createTextNode(' '+c.label));const note=add(review,'textarea');note.rows=2;note.maxLength=500;note.placeholder='Optional review note';note.value=c.note;box.onchange=()=>{c.reviewed=box.checked;refresh()};note.oninput=()=>{c.note=note.value;refresh()};}
 refresh();button(shell,'Save worksheet (JSON)',()=>save('collection-worksheet.json',JSON.stringify(L.readWorksheet(worksheet),null,2),'application/json'),true);
 button(shell,'Prepare printable checklist + CSV',async()=>{const snapshot=revision;const packet=await collectionPacket(L,worksheet);if(!active(v)||snapshot!==revision)return;rendered=packet;filesBox.replaceChildren();for(const a of packet)button(filesBox,'Download '+({checklist:'checklist',csv_tracker:'CSV tracker',html_workpage:'printable page'})[a.kind],()=>save(a.file_name,a.content,a.mime));onNotice('Prepared locally with the original JAR;VIS render function. No external action.')});
 button(shell,'Remember this meaning for next time',async()=>{await api('collection_memory',{goal,choice:w.goal.id,confirmed:true});if(active(v))onNotice('Meaning saved locally. No future check will run without your action.')});
 button(shell,'Start another check',()=>select(selected));button(shell,'Change what I mean',choose);
 const label=add(shell,'label','Open a saved worksheet (record only)');const open=add(label,'input');open.type='file';open.accept='.json';open.onchange=async()=>{try{if(!open.files[0]||open.files[0].size>32*1024*1024)throw Error('Choose a worksheet under 32 MiB');const saved=L.readWorksheet(await open.files[0].text());if(active(v)&&saved.goal.id!=='find-duplicates')result(saved,false,true)}catch(e){if(active(v))onNotice(e.message,true)}};
 onNotice(restored?'Saved manifest facts recomputed; no new file reads.':'Done. No files were copied, deleted or changed.');
 }
 if(initial&&initial!=='ambiguous')select(initial,remembered);else choose();
}
