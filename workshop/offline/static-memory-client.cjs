// Node/Electron client for the shared local SQLite card boundary.
// No HTTP, no execution of card payloads, no application process isolation.
const path=require('node:path'),{spawnSync}=require('node:child_process');
function client(app,{home=process.env.STATIC_MEMORY_HOME,python=process.env.STATIC_PYTHON}={}){
 if(!/^[a-z0-9][a-z0-9._-]{0,95}$/.test(app))throw Error('Use stable app namespace.');
 function call(action,opts=[],value){
  const args=[path.join(__dirname,'static_memory.py'),...(home?['--home',home]:[]),action,'--app',app,...opts];
  let proc=spawnSync(python||(process.platform==='win32'?'py':'python3'),[...(python||process.platform!=='win32'?[]:['-3']),...args],{input:value===undefined?undefined:JSON.stringify(value),encoding:'utf8',timeout:30000,maxBuffer:12*1024*1024,windowsHide:true});
  if(!python&&process.platform==='win32'&&proc.error?.code==='ENOENT')proc=spawnSync('python',args,{input:value===undefined?undefined:JSON.stringify(value),encoding:'utf8',timeout:30000,maxBuffer:12*1024*1024,windowsHide:true});
  if(proc.error)throw proc.error;if(proc.status!==0)throw Error(String(proc.stderr||'Memory request failed').slice(0,1000));return JSON.parse(proc.stdout);
 }
 return {head:key=>call('head',['--key',key]),search:(query='')=>call('search',['--query',query]),read:id=>call('read',['--id',id]),put:record=>{if(record.app&&record.app!==app)throw Error('App namespace mismatch');return call('put',[],{...record,app})}};
}
module.exports={client};
