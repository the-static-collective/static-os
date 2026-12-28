"""Generate browser adapter from source-owned pure JAR;VIS renderer.
The original renderWorkSpec + artifact functions and escape logic remain byte-exact.
Only Node-specific SHA and byte length bindings are replaced; async WebCrypto
fills every hash before any artifact can be exposed.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
src=(ROOT/'donors/collection/motif-goal-workpacket.mjs').read_text()
base=src[src.index('const hex='):src.index('export async function verifyPrepareSource')]
base=base.replace('const sha=x=>createHash("sha256").update(x).digest("hex");','const sha=()=>null; // filled by WebCrypto below before return')
kernel=src[src.index('function artifact('):src.index('export async function prepareLocalWork(')]
shim='const Buffer={byteLength:s=>new TextEncoder().encode(s).length};\n'
wrapper='''
export async function digest(s){const b=typeof s==='string'?new TextEncoder().encode(s):s;return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('')}
export async function collectionPacket(L,value){
 const w=L.readWorksheet(value);
 const contract=await digest(JSON.stringify({goal:w.goal,current:w.current,previous:w.previous}));
 const spec=L.worksheetSpec(w,contract);
 const rendered=renderWorkSpec(spec).filter(a=>['checklist','csv_tracker','html_workpage'].includes(a.kind));
 for(const a of rendered){if(a.kind==='csv_tracker')a.content+=L.worksheetCsv(w);a.bytes=Buffer.byteLength(a.content);if(a.bytes>16*1024*1024)throw Error('Artifact too large');a.sha256=await digest(a.content);a.file_name='collection-'+w.goal.id+'-'+a.kind+'.'+(a.kind==='checklist'?'txt':a.kind==='csv_tracker'?'csv':'html')}
 return rendered;
}
'''
# Unexport the raw renderer so provisional hash values cannot escape.
kernel=kernel.replace('export function renderWorkSpec','function renderWorkSpec')
(ROOT/'web/collection-renderer.mjs').write_text('// GENERATED from pinned JAR;VIS source by build_collection_renderer.py\n'+shim+base+kernel+wrapper)
