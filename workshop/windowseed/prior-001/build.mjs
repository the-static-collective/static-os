import fs from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
const native=stripTypeScriptTypes(fs.readFileSync('sources/idea-grove-playtable.ts','utf8'),{mode:'strip'}).replace(/^export\s+/gm,'');
const core=fs.readFileSync('core.js','utf8');
const app=fs.readFileSync('app.js','utf8');
const html=fs.readFileSync('shell.html','utf8').replace('/* NATIVE */',()=>native).replace('/* CORE */',()=>core).replace('/* APP */',()=>app);
fs.writeFileSync('WINDOWSEED.html',html);
