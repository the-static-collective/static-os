// Inspect a local file crossing in a fresh process. No assignment or build.
import assert from 'node:assert/strict';
import {open, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const [roads, input, output] = process.argv.slice(2);
const load = name => import(pathToFileURL(resolve(roads,'src',name+'.ts')));
const {CrossingFieldReceiver} = await load('transport-composition');
const {generateP256KeyPair} = await load('protocol');
const file = await open(input,'r');
let bundle;
try {
  const stat = await file.stat();
  assert.ok(stat.isFile() && stat.size<=65536,'expected a small receipt file');
  bundle=JSON.parse(await file.readFile('utf8'));
} finally {
  await file.close();
}
const {manifest,packets} = bundle;
assert.ok(Array.isArray(packets) && packets.length<=64);
const receiver = new CrossingFieldReceiver(manifest,{
  world_id:'world:local-inspection', particular:'particular:reader',
  signing_keys:await generateP256KeyPair(), allowed_carriers:['file-courier'],
});
for (const packet of packets) {
  const observation=await receiver.ingest(packet,new Date().toISOString());
  assert.notEqual(observation.status,'HOLD');
}
const result=await receiver.reconstruct();
assert.equal(result.state,'RECONSTRUCTED');
const {declared_kind,requested_effect,extensions}=result.crossing;
assert.equal(declared_kind,'MOONKARP_BUILD_RECEIPT');
assert.equal(requested_effect.kind,'inspect-only');
assert.equal(extensions.receipt.schema,'static-os.field/4');
await writeFile(output,JSON.stringify(extensions.receipt,null,2)+'\n',{flag:'wx'});
console.log('Read',manifest.crossing_id,'from file. Signer identity unconfirmed.');
