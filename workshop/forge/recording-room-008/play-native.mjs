import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {identifySource} from './native/phono/source.mjs';
import {admitObservations} from './native/phono/observations.mjs';
import {buildScore} from './native/phono/score.mjs';
import {mutateScore} from './native/phono/mutation.mjs';
import {resolvePerformance} from './native/phono/performance.mjs';
import {encodeMidi} from './native/phono/midi.mjs';
import {buildReceipt} from './native/phono/receipt.mjs';
import {hashCanonical} from './native/phono/provenance.mjs';
import {intakePhonographPerformance} from './native/static-live/phonograph-intake.js';
const require=createRequire(import.meta.url);
const {compile,freeze,receipt}=require('./native/metacarp/core.js');
const [op,dir]=process.argv.slice(2);
if(!dir)throw Error('usage: play-native.mjs seed|answer directory');
const write=(name,data)=>fs.writeFileSync(path.join(dir,name),JSON.stringify(data,null,2));
const read=name=>JSON.parse(fs.readFileSync(path.join(dir,name),'utf8'));
if(op==='seed'){
 // Entirely original symbolic specimen; no music fetched, no actual human performance claimed.
 const notes=[60,67,64,69,71,67,62,64,67,60,65,69,67,62,64,60];
 const motif=notes.map((note,i)=>({ticks:i%4===3?2:1,voices:[{id:'tone',note,velocity:i%4===0?80:62}]}));
 const bank=freeze('morning-motif',motif);const score=[{ticks:1,voices:[{id:'morning-motif'}]}];
 const plan=compile(score,bank);
 const performance={schema:'haunted-phonograph/resolved-performance/v1',sourceHash:hashCanonical({score,bank}),scoreHash:hashCanonical(plan),tempoBpm:96,ppq:480,events:plan.events.filter(x=>x.kind==='tone').map(x=>({tick:x.at*240,durationTicks:x.ticks*240,note:x.note,velocity:x.velocity,channel:0})),retainedUncertaintyRefs:[]};
 write('play-score.json',performance);write('metacarp-receipt.json',receipt(score,bank,96,[]));fs.writeFileSync(path.join(dir,'play.mid'),encodeMidi(performance));
}else if(op==='answer'){
 const base=read('play-score.json'),source=await identifySource(path.join(dir,'play.wav'));
 const declaration={schema:'haunted-phonograph/observation-declaration/v1',sourceHash:source.sha256,method:{id:'synthetic-authored-score',version:'1'},tempoBpm:base.tempoBpm,motifPitches:base.events.map(x=>x.note),motifDurationsQuarter:base.events.map(x=>x.durationTicks/480),harmonyQuality:{state:'unknown',uncertainty:{reason:'No inferred harmony claimed'}}};
 const observations=admitObservations({source,declaration}),score=buildScore({source,observations}),mutation=mutateScore({score,seed:'recording-room-008-original-symbolic-answer'}),performance=resolvePerformance({score,observations,mutationResult:mutation}),midi=encodeMidi(performance);
 const rec=buildReceipt({source,observations,score,mutationResult:mutation,performance,midiBytes:midi});
 const live=intakePhonographPerformance({performance,phonographReceipt:rec,liveIntent:{version:'static-live.live-intent/v0.1',song:{id:'morning-carp',title:'Morning Carp'},meter:'4/4',landmarks:[],requiredCapabilities:[],stems:[{id:'answer',kind:'always',path:'answer.wav',output:'local-mix'}],cues:{click:null,voice:null}}});
 write('answer-score.json',performance);write('phonography-receipt.json',rec);write('static-live-packet.json',live);fs.writeFileSync(path.join(dir,'answer.mid'),midi);
}else throw Error('Unknown phase');
