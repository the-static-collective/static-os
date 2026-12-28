const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const [compiled,dir]=process.argv.slice(2);
const {BandRuntime}=require(path.resolve(compiled,'runtime.js')), {EventStore}=require(path.resolve(compiled,'store.js'));
const h=n=>'sha256:'+crypto.createHash('sha256').update(fs.readFileSync(path.join(dir,n))).digest('hex');
const sessionId='recording-008-fictional',r=new BandRuntime();let i=0;
function send(type,payload){r.dispatch({id:'e'+i,type,sessionId,timestamp:i++,payload});}
send('session.opened',{sessionId});
send('participant.joined',{participantId:'symbolic',role:'SYNTHETIC_AUTHORED_SCORE_NOT_HUMAN'});
send('participant.joined',{participantId:'ace',role:'LOCAL_NATIVE_MODEL'});
for (const [participantId,clipId,name] of [['symbolic','play','play.wav'],['ace','dream','dream.wav']]){
 send('clip.proposed',{participantId,clipId,mediaType:'audio/wav',content:{name,sha256:h(name)}});send('clip.admitted',{clipId});
}
send('mix.rendered',{causalCutId:'e6',mixUrl:'local:'+h('mix.wav')});
const replay=new BandRuntime(EventStore.deserialize(r.getStore().serialize()));assert.equal(replay.getProjection().clips.size,2);assert.equal(replay.getProjection().clips.get('play').status,'admitted');assert.equal(replay.getProjection().clips.get('dream').status,'admitted');assert.equal(replay.getStore().getAll().length,8);
fs.writeFileSync(path.join(dir,'band-receipt.json'),JSON.stringify({schema:'static.recording.band-replay/v1',events:replay.getStore().getAll(),clipCount:2,syntheticParticipants:true,actualHumanActs:0,publication:false},null,2));
