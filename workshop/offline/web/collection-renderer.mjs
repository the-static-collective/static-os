// GENERATED from pinned JAR;VIS source by build_collection_renderer.py
const Buffer={byteLength:s=>new TextEncoder().encode(s).length};
const hex=/^[a-f0-9]{64}$/;
const control=/[\x00-\x08\x0b-\x1f\x7f]/;
const kinds=["checklist","csv_tracker","unsent_message","html_workpage"];
const knownDomains=new Set(["coffee_donation","volunteer_shift","community_event",
  "grocery_network","website","research","generic","river_reports"]);
const fail=(why,status=409)=>Object.assign(new Error("HOLD: "+why),{status});
const sha=()=>null; // filled by WebCrypto below before return
const escapeHtml=s=>String(s).replace(/[&<>"']/g,c=>({
 "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
})[c]);
function artifact(kind,basename,extension,mime,content){
 if(Buffer.byteLength(content)>30*1024)throw fail("oversized rendered work product");
 return {
  kind,file_name:basename+"-"+kind+"."+extension,
  mime,content,bytes:Buffer.byteLength(content),
  sha256:sha(content),
  saved_to_disk:false,downloaded:false,external_delivery:false
 };
}
function renderWorkSpec(s){
 if(!s||!knownDomains.has(s.domain)||!hex.test(s.goal_contract_id)||
    !Array.isArray(s.tracking_fields)||!Array.isArray(s.checklist_items)||
    s.external_delivery_permitted!==false||
    s.remote_execution_permitted!==false||
    s.execution_claim!==false||
    !s.goal_contract||s.allowed_outputs?.join("|")!==kinds.join("|"))
  throw fail("work packet rendering refused");
 const c=s.goal_contract;
 const description=c.completion_statement||
   ((c.goal==="any_fresh"?"One recent public river source report":
    "Recent reports for BOTH Blue Earth and Le Sueur")+
    " within "+c.freshness_hours+" hours");
 if(typeof description!=="string"||description.length>800)
   throw fail("unknown or too long definition of done");
 const subtitle="DEFINITION OF DONE (human-reviewed, not yet achieved)";
 const prefix="JAR;VIS / MOTIF-026\n"+
   "LOCAL WORK PACKET · NOT AN EXTERNAL ACTION\n"+
   "Goal contract SHA-256: "+s.goal_contract_id+"\n"+
   "Domain: "+s.domain+"\n"+subtitle+":\n"+description+"\n\n";
 const checklist=prefix+s.checklist_items.map((t,i)=>"☐ "+(i+1)+". "+t).join("\n")+
  "\n\nEVIDENCE STATUS: UNKNOWN until a human verifies actual outcomes.\n"+
  "No source requests or donor contacts were made by generating this packet.\n";
 const csv=s.tracking_fields.map(x=>'"'+x.replaceAll('"','""')+'"').join(",")+"\r\n";
 const unsent=prefix+"UNSENT DRAFT — DO NOT AUTOMATICALLY SEND\n"+
  "To: [select and ask an appropriate contact]\n"+
  "Subject: "+s.message_subject+"\n\n"+s.message_draft+
  "\n\n[Review, personalize, verify facts, and send yourself only if appropriate.]\n";
 const rows=s.checklist_items.map((item,i)=>
  "<li><label><input type=\"checkbox\"/> "+escapeHtml(item)+"</label></li>").join("\n");
 const html="<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"/>"+
  "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"/>"+
  "<title>Local Goal Work Page</title><style>body{font:16px/1.6 system-ui;"+
  "max-width:54rem;margin:2rem auto;padding:1.5rem;color:#23251c;background:#faf7f0}"+
  "main{border:1px solid #c6b99f;padding:2rem;background:white}"+
  "li{padding:.5rem}small{color:#655d51}"+
  "@media print{body{margin:0;background:#fff}main{border:0}}</style></head>"+
  "<body><main><p>JAR;VIS · MOTIF-026 · LOCAL ONLY</p><h1>Definition of done</h1>"+
  "<p>"+escapeHtml(description)+"</p>"+
  "<small>Goal contract SHA-256: "+s.goal_contract_id+"</small>"+
  "<h2>Next accountable steps</h2><ol>"+rows+"</ol>"+
  "<h2>Proof of completion</h2><p>Record real evidence below. "+
  "Nothing here is independently verified.</p><p>Evidence: __________________</p>"+
  "<p>Person confirming completion: __________________</p>"+
  "<p><strong>NO MESSAGES SENT · NO WORK PERFORMED</strong></p>"+
  "</main></body></html>\n";
 const basename="jarvis-"+s.domain.replaceAll("_","-");
 return [
  artifact("checklist",basename,"txt","text/plain;charset=utf-8",checklist),
  artifact("csv_tracker",basename,"csv","text/csv;charset=utf-8",csv),
  artifact("unsent_message",basename,"txt","text/plain;charset=utf-8",unsent),
  artifact("html_workpage",basename,"html","text/html;charset=utf-8",html)
 ];
}

export async function digest(s){const b=typeof s==='string'?new TextEncoder().encode(s):s;return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('')}
export async function collectionPacket(L,value){
 const w=L.readWorksheet(value);
 const contract=await digest(JSON.stringify({goal:w.goal,current:w.current,previous:w.previous}));
 const spec=L.worksheetSpec(w,contract);
 const rendered=renderWorkSpec(spec).filter(a=>['checklist','csv_tracker','html_workpage'].includes(a.kind));
 for(const a of rendered){if(a.kind==='csv_tracker')a.content+=L.worksheetCsv(w);a.bytes=Buffer.byteLength(a.content);if(a.bytes>16*1024*1024)throw Error('Artifact too large');a.sha256=await digest(a.content);a.file_name='collection-'+w.goal.id+'-'+a.kind+'.'+(a.kind==='checklist'?'txt':a.kind==='csv_tracker'?'csv':'html')}
 return rendered;
}
