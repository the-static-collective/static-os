// Offline source adapters. Node 24 with two pinned local reLATTE checkouts.
import assert from 'node:assert/strict';
import {readFile, writeFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const [root, relatte, briar] = process.argv.slice(2);
const source = (dir, name) => import(pathToFileURL(resolve(dir, 'src', name + '.ts')));
const {generateP256KeyPair, sealCrossingEnvelope} = await source(relatte,'protocol');
const {createCrossingFieldManifest, CrossingFieldReceiver, makeCarrierFragment}
  = await source(relatte,'transport-composition');
const {prepareBriarInvitation} = await source(briar,'briar-door');
const receipt = JSON.parse(await readFile(join(root,'field.json'),'utf8'));
assert.equal(receipt.schema, 'static-os.field/4');
const at = () => new Date().toISOString();
const crossing = await sealCrossingEnvelope({
  schema:'relatte.crossing-envelope/v0', protocol_version:'0',
  source_particular:'particular:moonkarp', source_world:'world:workshop',
  source_history_head:null, parents:[], declared_kind:'MOONKARP_BUILD_RECEIPT',
  payload_refs:[], requested_effect:{kind:'inspect-only',authority:'receiver-local'},
  capability_ref:null, privacy_policy:null, audience_policy:null, return_address:null,
  created_at:at(), extensions:{receipt},
}, await generateP256KeyPair());
const manifest = await createCrossingFieldManifest(crossing,256);
const receiver = new CrossingFieldReceiver(manifest,{
  world_id:'world:local-replay', particular:'particular:replay',
  signing_keys:await generateP256KeyPair(), allowed_carriers:['file-courier'],
});
const packets = [];
for (let index=0; index<manifest.fragment_count; index++) {
  const packet = await makeCarrierFragment({crossing,manifest,index,carrier:'file-courier',
    route_id:'workshop',sent_at:at()});
  packets.push(packet);
  if (index!==1) assert.equal((await receiver.ingest(packet,at())).status,'STORED');
}
const missing = await receiver.reconstruct();
assert.equal(missing.state,'INCOMPLETE');
assert.deepEqual(missing.missing,[1]);
assert.equal((await receiver.ingest(packets[0],at())).status,'DUPLICATE');
assert.equal((await receiver.ingest(packets[1],at())).status,'STORED');
const restored = await receiver.reconstruct();
assert.equal(restored.state,'RECONSTRUCTED');
assert.deepEqual(restored.crossing.extensions.receipt,receipt);
const invitation = prepareBriarInvitation(crossing.crossing_id,'Inspect the MoonKarp build receipt.');
const output = {manifest,packets,invitation,scope:'local replay only',sent:false};
await writeFile(join(root,'courier.json'),JSON.stringify(output,null,2)+'\n',{flag:'wx'});
console.log('Reassembled',packets.length,'file fragments after gap and duplicate. Invitation unsent.');
