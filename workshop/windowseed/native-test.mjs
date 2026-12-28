import fs from 'node:fs';import {stripTypeScriptTypes} from 'node:module';import assert from 'node:assert/strict';import {test,describe} from 'node:test';import {createHash} from 'node:crypto';
const manifest=JSON.parse(fs.readFileSync('sources/manifest.json'));
for(const x of manifest){const file='sources/'+x.repo+'-'+x.path.split('/').at(-1);const b=fs.readFileSync(file);assert.equal(createHash('sha1').update(Buffer.concat([Buffer.from('blob '+b.length+'\0'),b])).digest('hex'),x.blob)}
console.log('5 exact Git blobs verified');
const source=stripTypeScriptTypes(fs.readFileSync('sources/idea-grove-playtable.ts','utf8'),{mode:'strip'});const url='data:text/javascript;base64,'+Buffer.from(source).toString('base64');
const native=await import(url);
const expect=x=>({toEqual:y=>assert.deepEqual(x,y),toBe:y=>assert.equal(x,y),toBeTruthy:()=>assert.ok(x),toContain:y=>assert.ok(x.includes(y))});
const code=stripTypeScriptTypes(fs.readFileSync('sources/idea-grove-playtable.test.ts','utf8'),{mode:'strip'}).replace(/import \{ describe, expect, test \} from "bun:test";/,'').replace(/import \{[\s\S]*?\} from "\.\/playtable";/,'');
new Function('describe','test','expect',...Object.keys(native),code)(describe,test,expect,...Object.values(native));
