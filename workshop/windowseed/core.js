const W = (() => {
 const VERSION='windowseed.book/v1', SEED='windowseed.seed/v1';
 const MAX=3500000, str=(x,n)=>typeof x==='string'&&x.length<=n, non=(x,n)=>str(x,n)&&!!x.trim(), obj=x=>x&&typeof x==='object'&&!Array.isArray(x), exact=(x,ks)=>obj(x)&&Object.keys(x).sort().join('|')===ks.slice().sort().join('|'), integer=(x,a,b)=>Number.isInteger(x)&&x>=a&&x<=b;
 const uuid=()=>globalThis.crypto?.randomUUID?.()||'id-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2);
 const clone=x=>JSON.parse(JSON.stringify(x));
 const fail=m=>{throw Error(m)};
 const date=x=>str(x,40)&&Number.isFinite(Date.parse(x));
 const colors=['cream','rose','sage','blue','plain'];
 const seed=(title,rule,prompts)=>({schema:SEED,title,rule,prompts});
 const seeds=[
 seed('Word Garden','One person writes a phrase. Another writes the first thing that comes to mind. Keep branching, or stop whenever you like.',[
 'Write a word that feels like the weather inside you. Invite someone to answer with the first word that comes to mind.',
 'Choose an ordinary object. Give it two unusual names, then compare them.',
 'Begin a list called “Things that almost sound like each other.” Let a reply become a list of its own.',
 'Trade a word in another language, a sound, or a made-up word. Invent a meaning together.',
 'Leave a phrase unfinished and offer the other person the rest of the page.',
 'Pick two words from your conversation and invent a third that belongs to neither alone.']),
 seed('The Common Table','Share an edible thing or a conversation about food; no shopping or cooking required.',[
 'Ask about a food that reminds someone of home. If invited, record a detail.',
 'Invent a name for a snack made from what is already available.',
 'Draw a tiny menu for a meal you could share someday.',
 'Trade two memories of the same kind of food. Let the differences stand.',
 'Leave a place on the page for someone else’s recipe.']),
 seed('The Places We Return To','Encounter familiar places or old images anew, with permission.',[
 'Choose a view you can see now. Notice one thing you have overlooked.',
 'Look at an old photograph you are allowed to share. Ask what lies outside the frame.',
 'Each draw a place from memory without correcting the other.',
 'Make a tiny map to somewhere you would enjoy returning together.',
 'Give a familiar corner a new name.']),
 seed('Things Made by Hand','Find available and permitted materials. Make, mend, or imagine something small.',[
 'Choose two ordinary materials. Imagine something small they could become together.',
 'Teach someone one move you know how to do.',
 'Draw a useful little object before trying to make it.',
 'Make something for another person only if they want it.',
 'Name an object you could repair, and one thing to learn first.']),
 seed('The Unwritten Page','Invent a form of play, or leave the page entirely empty.',[
 'Write one rule for a game that lasts only five minutes.',
 'Give someone an empty rectangle to fill however they want.',
 'Invent a greeting for a day that has no special name.',
 'Write an invitation without specifying any outcome.',
 'Make a rule that gives everyone permission to change the rules.'])
 ];
 function validateSeed(s){
 if(!exact(s,['schema','title','rule','prompts'])||s.schema!==SEED||!non(s.title,100)||!non(s.rule,800)||!Array.isArray(s.prompts)||s.prompts.length<2||s.prompts.length>12||!s.prompts.every(p=>non(p,600)))fail('This is not a clean WINDOWSEED seed (title, rule and 2–12 invitations only).');
 return clone(s);
 }
 function createBook(title,count,game=seeds[0]){
 if(!non(title,100)||!integer(count,1,12))fail('Name your book and choose 1–12 spreads.');
 return {schema:VERSION,id:uuid(),title,created:new Date().toISOString(),count,seed:validateSeed(game),voices:[{id:uuid(),name:'Me'},{id:uuid(),name:'Guest'}],invitations:[],materials:[]};
 }
 function deal(book,spread,nonce=uuid(),at=new Date().toISOString()){
 if(!integer(spread,0,book.count-1))fail('Unknown spread');
 const cards=book.seed.prompts.map((p,i)=>({id:'prompt-'+i,label:book.seed.title,text:p,scope:'creative-invitation',origin:'workspace-idea'}));
 const hand=dealPlaytable(cards,{seed:nonce,birthday:at,count:3});
 return hand.cards.map(c=>({id:uuid(),spread,original:c.text,text:c.text,game:book.seed.title,rule:book.seed.rule,status:'offered',deal:hand.id,at}));
 }
 function addInvitation(book,spread,text){
 if(!non(text,600))fail('Write an invitation first.');
 return {id:uuid(),spread,original:text,text,game:'Your invitation',rule:'Open to change.',status:'offered',deal:'human',at:new Date().toISOString()};
 }
 function makeMaterial(book,spread,side,kind,voice,text,image='',invitation=null){
 if(!integer(spread,0,book.count-1)||!['tomorrow','today'].includes(side)||!['note','photo','drawing'].includes(kind)||!book.voices.some(v=>v.id===voice)||!str(text,2000)||(!text.trim()&&kind==='note')||kind!=='note'&&!validImage(image)||kind==='note'&&image!=='')fail('Add a valid material.');
 if(invitation!==null&&!(side==='today'&&book.invitations.some(i=>i.id===invitation&&i.status==='accepted')))fail('Choose an accepted invitation, or leave the encounter independent.');
 const n=book.materials.filter(m=>m.spread===spread&&m.side===side).length;
 return {id:uuid(),spread,side,kind,voice,text,image,invitation,replyTo:null,at:new Date().toISOString(),x:8+(n%3)*13,y:5+(n%5)*15,w:kind==='note'?65:49,rotation:0,color:kind==='note'?'cream':'plain'};
 }
 function validImage(s){return str(s,800000)&&/^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/]+={0,2}$/.test(s)}
 function validateBook(b){
 if(!exact(b,['schema','id','title','created','count','seed','voices','invitations','materials'])||b.schema!==VERSION||!non(b.id,100)||!non(b.title,100)||!date(b.created)||!integer(b.count,1,12))fail('Invalid book header.');
 validateSeed(b.seed);
 if(!Array.isArray(b.voices)||!integer(b.voices.length,1,12)||!b.voices.every(v=>exact(v,['id','name'])&&non(v.id,100)&&non(v.name,60))||new Set(b.voices.map(v=>v.id)).size!==b.voices.length)fail('Invalid voices.');
 if(!Array.isArray(b.invitations)||b.invitations.length>300||!b.invitations.every(i=>exact(i,['id','spread','original','text','game','rule','status','deal','at'])&&non(i.id,100)&&integer(i.spread,0,b.count-1)&&non(i.original,600)&&non(i.text,600)&&non(i.game,100)&&non(i.rule,800)&&['offered','accepted','declined'].includes(i.status)&&non(i.deal,150)&&date(i.at))||new Set(b.invitations.map(i=>i.id)).size!==b.invitations.length)fail('Invalid invitations.');
 if(!Array.isArray(b.materials)||b.materials.length>500||!b.materials.every(m=>exact(m,['id','spread','side','kind','voice','text','image','invitation','replyTo','at','x','y','w','rotation','color'])&&non(m.id,100)&&integer(m.spread,0,b.count-1)&&['tomorrow','today'].includes(m.side)&&['note','photo','drawing'].includes(m.kind)&&b.voices.some(v=>v.id===m.voice)&&str(m.text,2000)&&(m.kind==='note'?m.image===''&&!!m.text.trim():validImage(m.image))&&(m.invitation===null||m.side==='today'&&b.invitations.some(i=>i.id===m.invitation))&&(m.replyTo===null||m.replyTo!==m.id&&b.materials.some(p=>p.id===m.replyTo&&p.spread===m.spread&&p.side===m.side))&&date(m.at)&&integer(m.x,0,95)&&integer(m.y,0,95)&&integer(m.w,20,100)&&integer(m.rotation,-180,180)&&colors.includes(m.color))||new Set(b.materials.map(m=>m.id)).size!==b.materials.length)fail('Invalid page material.');
 if(JSON.stringify(b).length>MAX)fail('This volume is too large for the local shelf. Export it before starting a new one.');
 return clone(b);
 }
 return {VERSION,SEED,MAX,colors,seeds,uuid,clone,validateSeed,createBook,deal,addInvitation,makeMaterial,validateBook};
})();
