"use strict";
const fs=require('fs'),crypto=require('crypto'),{esc,normalize,bookHTML}=require('./native/lemonpress/bookmaker.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const check=(v,m)=>{if(!v)throw Error(m)};
const raw=fs.readFileSync(0,'utf8');check(Buffer.byteLength(raw)<=10*1024*1024,'packet exceeds budget');
const p=JSON.parse(raw);
check(p.schema==='static.foundry.photo-book/v1'&&p.publication===false&&Array.isArray(p.pages)&&p.pages.length>0&&p.pages.length<=12,'wrong bounded packet');
const b=normalize(p.title,'',p.pages.map(x=>x.caption).join('\n\n'),'A private photographic edition');
let figures='';
for(const x of p.pages){
 check(typeof x.caption==='string'&&x.caption.length<=160&&typeof x.jpeg==='string'&&/^[A-Za-z0-9+/]+={0,2}$/.test(x.jpeg),'bad page');
 const img=Buffer.from(x.jpeg,'base64');check(img.length>3&&img.length<=512*1024&&img[0]===255&&img[1]===216&&sha(img)===x.sha256,'preview mismatch');
 figures+='<figure style="margin:2rem 0;break-inside:avoid"><img style="width:100%;height:auto;border-radius:4px" alt="'+esc(x.caption)+'" src="data:image/jpeg;base64,'+x.jpeg+'"><figcaption>'+esc(x.caption)+'</figcaption></figure>';
}
const html=bookHTML(b).replace('</main>',figures+'</main>');
process.stdout.write(JSON.stringify({schema:'static.foundry.edition/v1',html,sha256:sha(html),pages:p.pages.length,publication:false}));
