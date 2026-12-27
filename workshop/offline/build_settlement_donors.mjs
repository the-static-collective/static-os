import fs from 'node:fs';import {stripTypeScriptTypes} from 'node:module';
const root='donors/plenty/';
for(const [src,dest] of [['src/lib/plentySpecimen/index.ts','web/plenty-native.mjs'],['src/lib/clockworkMap.ts','web/clockwork-native.mjs']]){
 const data=fs.readFileSync(root+src,'utf8');fs.writeFileSync(dest,stripTypeScriptTypes(data,{mode:'transform'}));
}
// Native tests use .js imports to match TypeScript's emitted JS. Rebuild alongside sources.
for(const dir of ['src/lib/plentySpecimen','src/lib','tests']){
 for(const name of fs.readdirSync(root+dir).filter(x=>x.endsWith('.ts'))){
  const f=root+dir+'/'+name;fs.writeFileSync(f.replace(/\.ts$/,'.js'),stripTypeScriptTypes(fs.readFileSync(f,'utf8'),{mode:'transform'}).replace("'../src/lib/clockworkMap'","'../src/lib/clockworkMap.js'"));
 }
}
fs.writeFileSync(root+'package.json','{"type":"module"}\n');
