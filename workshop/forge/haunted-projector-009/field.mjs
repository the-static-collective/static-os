import fs from 'node:fs';import {FractalSignalPattern,envelope} from './native/humkin/signal-weather.mjs';
// Native radio cue law unchanged. Cinematic mapping is new, explicitly separate.
const pattern=new FractalSignalPattern(9009n),rows=[];let t=0;
while(t<60){const c=pattern.next();t+=c.delayMs/1000;if(t>=60)break;rows.push({at:t,delayMs:c.delayMs,durationMs:c.durationMs,depth:c.depth,gesture:'material light / camera breath'});t+=c.durationMs/1000;}
const samples=Array.from({length:1440},(_,i)=>{const t=i/24;let light=0;for(let c of rows)light+=envelope((t-c.at)/(c.durationMs/1000))*c.depth;return Number(light.toFixed(9));});
const result={schema:'static.projector.field/v1',nativeSeed:9009,frames:1440,fps:24,seconds:60,cues:rows,visualSamples:samples,nonclaim:'Visual mapping of original cue envelope; not a native video algorithm, no RF signal claim.'};
fs.writeFileSync(process.argv[2],JSON.stringify(result,null,2));console.log(rows);
