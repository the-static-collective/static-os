(function(){
// Fixed operators over plain text. Imported recipes are data, never programs.
const opNames = {
  trim:'Trim edges', nonblank:'Drop blanks', basename:'File name', stem:'Strip extension',
  lower:'Lowercase', upper:'Uppercase', unique:'Remove duplicates', sort:'Sort',
  reverse:'Reverse', audio:'Audio only', underscores:'Spaces to underscores'
};
const names = Object.keys(opNames);
const bytes = s => new TextEncoder().encode(s).length;
const lowerASCII = s => s.replace(/[A-Z]/g, ch=>ch.toLowerCase());
function step(rows, op) {
  switch (op) {
    case 'trim': return rows.map(s=>s.replace(/^[ \t]+|[ \t]+$/g,''));
    case 'nonblank': return rows.filter(s=>/[^ \t]/.test(s));
    case 'basename': return rows.map(s=>s.split(/[\\/]/).pop());
    case 'stem': return rows.map(s=>{
      const dot=s.lastIndexOf('.');
      return dot>Math.max(0,s.lastIndexOf('/')+1,s.lastIndexOf('\\')+1) ? s.slice(0,dot) : s;
    });
    case 'lower': return rows.map(lowerASCII);
    case 'upper': return rows.map(s=>s.replace(/[a-z]/g, ch=>ch.toUpperCase()));
    case 'unique': return Array.from(new Set(rows));
    case 'sort': return rows.slice().sort();
    case 'reverse': return rows.slice().reverse();
    case 'audio': return rows.filter(s=>/\.(mp3|wav|flac|ogg|m4a|opus|aac)$/.test(lowerASCII(s)));
    case 'underscores': return rows.map(s=>s.replaceAll(' ','_'));
    default: throw Error('Unknown operation.');
  }
}
function applySteps(text, steps) {
  if(typeof text!=='string'||bytes(text)>65536) throw Error('Use up to 64 KiB of UTF-8 text.');
  if(!Array.isArray(steps)||steps.length<1||steps.length>12||steps.some(k=>!names.includes(k)))
    throw Error('Unrecognized tool steps.');
  const rows=text.replace(/\r\n?/g,'\n').split('\n');
  return steps.reduce(step,rows).join('\n');
}
function checkExamples(tests) {
  if(!Array.isArray(tests)||tests.length!==2||!tests.every(pair=>Array.isArray(pair)&&pair.length===2&&
    pair.every(s=>typeof s==='string'&&bytes(s)<=2048)))
    throw Error('Give two input and output pairs, up to 2 KiB per box.');
  if(tests[0][0]===tests[1][0]||tests.every(([a,b])=>a===b))
    throw Error('Use different inputs and show at least one change.');
}
function checked(t) {
  if(!t||t.schema!=='carpcrater.tool/v2'||Object.keys(t).sort().join()!=='name,schema,steps,tests'||
      typeof t.name!=='string'||!t.name.trim()||bytes(t.name)>128) throw Error('Invalid tool or name.');
  checkExamples(t.tests);
  for(const [x,y] of t.tests) if(applySteps(x,t.steps)!==y) throw Error('Recipe failed replay.');
  return t;
}
function checkShelf(items) {
  if(!Array.isArray(items)||items.length>8) throw Error('Shelf limit is eight tools.');
  if(new Set(items.map(t=>checked(t).name)).size!==items.length) throw Error('Use a unique tool name.');
  return items;
}
function learn(tests, items) {
  checkExamples(tests);
  const blocks=checkShelf(items).map(t=>({title:t.name,steps:t.steps,kept:true}))
    .concat(names.map(n=>({title:opNames[n],steps:[n],kept:false})));
  const [[x,y],[probe,answer]]=tests;
  let frontier=[{steps:[],path:[],rows:x.replace(/\r\n?/g,'\n').split('\n')}], tried=0, fitted=0;
  for(let depth=1;depth<=3;depth++){
    const next=[], seen=new Set(), winners=[];
    for(const p of frontier) for(const op of blocks){
      const steps=p.steps.concat(op.steps), key=steps.join('/');
      if(steps.length>12||seen.has(key))continue;
      seen.add(key); tried++;
      const rows=op.steps.reduce(step,p.rows),path=p.path.concat(op);
      if(rows.join('\n')===y){
        fitted++;
        if(applySteps(probe,steps)===answer)winners.push({path,steps});
      }
      if(depth<3) next.push({rows,path,steps});
    }
    if(winners.length) return {tried,fitted,winners};
    frontier=next;
  }
  return {tried,fitted,winners:[]};
}

window.CarpEngine={learn,applySteps,checked,checkShelf,opNames};
})();
