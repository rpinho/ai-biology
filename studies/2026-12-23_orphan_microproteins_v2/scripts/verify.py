from fetch import *
from Bio.Seq import Seq
import csv,collections,re
top=selection()
assert len(top)==len(list(csv.DictReader(open('results/audit.tsv'),delimiter='\t')))==50
assert len(set(r['aa'] for r in top))==50
ranks={}
for l in gzip.open(orig/'data/pccr_v50.bed.gz','rt'):
    if l.startswith('track'):continue
    f=l.split('\t')
    ranks.setdefault(f[0],[]).append((int(f[1]),int(f[2]),f[5],int(f[3]),float(re.search('PhyloCSF-Psi:</b></td><td> ([-0-9.]+)',f[12]).group(1))))
for r in top:
    coords=[p for a,b in r['blocks'] for p in range(a,b)]
    if r['strand']=='-':coords.reverse()
    pos=[min(coords[i:i+3]) for i in range(0,len(coords)-3,3) if abs(coords[i]-coords[i+2])==2]
    covered={}
    for a,b,st,rank,psi in ranks[r['chrom']]:
        if st==r['strand'] and a<r['blocks'][-1][1] and b>r['blocks'][0][0]:
            for p in pos:
                if a<=p<b and (p-a)%3==0:covered[p]=(rank,psi)
    assert (len(covered),min(t[0] for t in covered.values()),max(t[1] for t in covered.values()))==(r['pccr_codons'],r['rank'],r['psi'])
    for k,a,b in blocks(r):
        for tr in ['dna','overlap','ref','maf','cactus','epo']:assert path(tr+'_'+k).exists()
    for prefix in ('pm_seq','ep_seq','pm_host','ep_host'):assert path(prefix+'_'+r['id']).exists()
    fit=json.load(open('results/fits/'+r['id']+'.json'))
    assert len(fit['species'])==fit['intact']['n']
    if 'omega' in fit['intact']:assert len(set(fit['species']))>=10
surv=json.load(open('results/survivors.json'))
assert [s['id'] for s in surv]==['O21']
for s in surv:
    assert str(Seq(s['cds']).translate())==s['aa']+'*'
    assert all(Path(p).exists() for p in s['gate1']['receipts'])
    assert all(Path(z['path']).exists() for z in s['gate3']['literature'].values())
assert len(json.load(open('results/O21_literature.json')))==22
assert not any(r['contains_peptide'] for r in json.load(open('results/O21_literature.json')))
print('PASS: scores, translations, raw query coverage, taxon counts, final records, paper checks')
