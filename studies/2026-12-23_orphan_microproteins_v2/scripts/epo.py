"""Secondary Ensembl alignment check, never pool counts with UCSC."""
import model
from fetch import *
import io,re
from Bio import Phylo
from Bio.Seq import Seq
from collections import Counter
def check(r):
    sets=[]
    for k,a,b in blocks(r):
        if not path('epo_'+k).exists():return dict(status='no complete EPO_EXTENDED coverage')
        data=read('epo_'+k)
        if isinstance(data,dict) and 'no alignment available' in data.get('error',''):return dict(status='no complete EPO_EXTENDED coverage')
        part,=data
        rec=part['alignments']
        h=rec[0]
        assert h['species']=='homo_sapiens' and h['start']==a+1 and h['end']==b
        names=Counter(x['species'] for x in rec)
        rows={x['species']:x for x in rec if names[x['species']]==1 and len(x['seq'])==len(h['seq'])}
        sets.append((rows,part['tree']))
    complete={}
    for sp in sorted(set.intersection(*(set(d) for d,t in sets))):
        ss=[d[sp] for d,t in sets]
        if len(set((a['seq_region'],a['strand']) for a in ss))!=1:continue
        if any((a['start']-b['start'])*a['strand']>=0 for a,b in zip(ss,ss[1:])):continue
        ref=''.join(d['homo_sapiens']['seq'] for d,t in sets)
        other=''.join(d[sp]['seq'] for d,t in sets)
        s=''.join(y for x,y in zip(ref,other) if x!='-' or y!='-').upper()
        if len(s)!=len(r['cds']) or set(s)-set('ACGT'):continue
        if r['strand']=='-':s=str(Seq(s).reverse_complement())
        if s[:3]=='ATG' and s[-3:] in ['TAA','TGA','TAG'] and '*' not in str(Seq(s[:-3]).translate()):complete[sp]=s
    assert complete['homo_sapiens']==r['cds']
    T=Phylo.read(io.StringIO(sets[0][1]),'newick')
    for leaf in T.get_terminals():
        for sp in sorted(complete,key=len,reverse=True):
            if leaf.name.startswith(sp+'_'):
                leaf.name=sp;break
    ct=Counter(l.name for l in T.get_terminals())
    complete={k:v for k,v in complete.items() if ct[k]==1}
    assert 'homo_sapiens' in complete
    model.tree=T
    return dict(status='aligned',intact=model.fit(complete),sequences=complete)
if __name__=='__main__':
    output={}
    for r in selection():
        d=check(r)
        output[r['id']]=d
        print(r['id'],d.get('intact'),flush=True)
    dump('results/epo.json',output)
