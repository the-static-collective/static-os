"""Native policy differential, compiler and lineage proofs without a VM."""
import itertools
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

from test_resurrection import ROOT, unpack
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'carpcrater/vendor')]
import reason_spine
from moonkarp import check_plan, r

HARNESS=r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <unistd.h>
#include <string.h>
#include "choice.h"
static void fail(const char *what) { __builtin_trap(); }
#include "fork.h"
int main(void) {
    for (int k=0;k<729;k++) {
        struct review r;
        int a=k, winner, score;
        for (int i=0;i<6;i++) { r.vote[i/2][i%2]=a%3-1; a/=3; }
        int p=choose(&r,&winner,&score);
        printf("%d %d %d\n",p,winner,score);
    }
    char out[32];
    if (plan(319,2,out) || plan(700,0,out) || eligible("mix-tf",700,1)
        || eligible("mix-tu",590,2) || !eligible("mix-tfd",600,2)) return 1;
    if (!fork_recipe("mix-td","f",out) || strcmp(out,"mix-tfd")
        || fork_recipe("mix-td","u",out) || fork_recipe("mix-t","t",out)
        || fork_recipe("mix-t","f;n",out) || fork_recipe("humkin","n",out)) return 2;
    for (int m=512;m<=768;m+=256)
        for (int c=1;c<=2;c++) if (!plan(m,c,out)) return 3;
    return 0;
}
'''


class Moon(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.w=Path(tmp.name)

    def test_native_spine(self):
        exe=self.w/'decide'
        sp.run(['cc','-x','c','-I',ROOT/'resurrection','-o',exe,'-'],input=HARNESS,text=True,check=True)
        lines=sp.check_output([exe],text=True).splitlines()
        probes=['history','spare','both']
        model={'question':'Which components fit?','goal':'Build a local tool',
               'tests':[{'id':p,'cost':(i+1)/10} for i,p in enumerate(probes)],
               'hypotheses':[{'id':str(h),'predictions':dict(zip(probes,
                 ['yes' if v else 'no' for v in (h&1,h&2,h==3)]))} for h in range(4)]}
        for k in range(729):
            rows=[]
            for i in range(6):
                vote=(k//3**i)%3
                if vote:
                    rows.append(dict(source_root=str(i%2),test=probes[i//2],
                                     outcome=['','no','yes'][vote],status='reviewed',review_receipt='fixture'))
            result=reason_spine.analyze(dict(model,reports=rows))
            p,w,score=map(int,lines[k].split())
            if p>=0:
                probe=result['next_probe']
                self.assertEqual(result['result'],'PROPOSE_PROBE')
                self.assertEqual((probes[p],score),(probe['id'],round(probe['selection_score']*1e6)))
            else:
                self.assertEqual(result['result'],{-1:'VERIFY_HYPOTHESIS_NOT_TRUTH',
                    -2:'HOLD_CONTESTED_REPORTS',-3:'HOLD_MODEL_FALSIFIED',
                    -4:'HOLD_INFORMATION_NOT_WORTH_COST'}[p])
                if p==-1:
                    self.assertEqual(result['remaining_hypotheses'],[str(w)])
        for i,(m,c) in enumerate(itertools.product((512,768),(1,2))):
            trace='\n'.join(lines[729+i*4:733+i*4])
            check_plan(trace,m,c,'mix-t'+('f' if c==2 else '')+('d' if m==768 else ''))
            with self.assertRaises(ValueError):
                check_plan(trace.replace('900000','0'),m,c,'mix-t')

    def test_grammar(self):
        for bad in ['mix-','mix-nf','mix-fd;','mix-tb','mix-du','mix-x','mix-f\n','mix-ff','../mix-t']:
            self.assertFalse(r.valid(bad))
        names=['mix-'+''.join(ops) for ops in itertools.product(['','t','b'],['','f'],['','d','u'],['','n']) if any(ops)]
        self.assertEqual(sum(map(r.valid,names)),35)

    def test_plan(self):
        if 'STATIC_SEED' not in os.environ:
            self.skipTest('Set STATIC_SEED to a MoonKarp seed')
        seed=Path(os.environ['STATIC_SEED'])
        plan=dict(schema='static-os.plan/4',architecture='x86_64',purpose='mix-tfdn',memory_mib=768,cpus=2)
        for change in [dict(memory_mib=512),dict(cpus=True),dict(cpus=1),dict(purpose='mix-du'),
                       dict(schema='static-os.plan/3'),dict(command='run')]:
            with self.assertRaises(ValueError):
                r.realize(seed,dict(plan,**change),self.w/'bad')
        with self.assertRaisesRegex(ValueError,'LOADOUT'):
            r.realize(seed,plan,self.w/'bad',fence=[])
        self.assertFalse((self.w/'bad').exists())
        receipt=r.realize(seed,plan,self.w/'built')
        self.assertEqual(receipt['gate']['disposition'],'BIND')
        self.assertEqual(unpack((self.w/'built/root.cpio').read_bytes())['profile'],b'mix-tfdn')

    def test_compile_all(self):
        if 'STATIC_SEED' not in os.environ:
            self.skipTest('Set STATIC_SEED to a MoonKarp seed')
        seed=Path(os.environ['STATIC_SEED'])
        data='one/Moon.wav|two/moon.mp3|one/Moon.wav|cover.png|Air.ogg'
        for i,ops in enumerate(itertools.product(['','t','b'],['','f'],['','d','u'],['','n'])):
            if not any(ops): continue
            name='mix-'+''.join(ops)
            output=self.w/str(i)
            r.image(seed,name,output,['humkin','mix-t'])
            files=unpack(output.read_bytes())
            self.assertEqual(files['lineage'],('humkin\nmix-t\n'+name+'\n').encode())
            self.assertIn('recipe.c',files)
            if 'lib/libc.so' in files:
                self.assertNotIn('lib/libc.so.6',files)
                (self.w/'lib').mkdir(exist_ok=True)
                lib=self.w/'lib/libc.so'
                lib.write_bytes(files['lib/libc.so'])
                lib.chmod(0o755)
            tool=self.w/'tool'
            tool.write_bytes(files['tool'])
            tool.chmod(0o755)
            names=data.split('|')
            if ops[0]: names=[n.split('/')[-1] for n in names]
            if ops[0]=='t': names=[n.split('.')[0] for n in names if not n.endswith('.png')]
            if ops[1]: names=[n.lower() for n in names]
            if ops[2]=='u': names=list(dict.fromkeys(names))
            if ops[2]=='d': names=[n for j,n in enumerate(names) if names[:j].count(n)==1]
            if ops[3]: names=[f'{j}. {n}' for j,n in enumerate(names,1)]
            self.assertEqual(sp.check_output(['./tool',data],cwd=self.w,text=True).splitlines(),names,name)
            output.unlink()
        with self.assertRaises(ValueError):
            r.image(seed,'mix-t',self.w/'bad',['humkin']*41)
        shutil.copytree(seed,self.w/'changed')
        (self.w/'changed/parts.c').write_text('changed')
        with self.assertRaisesRegex(ValueError,'changed seed'):
            r.image(self.w/'changed','mix-t',self.w/'bad')


if __name__=='__main__':
    unittest.main()
