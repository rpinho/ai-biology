from fetch import *
from Bio import Phylo
from Bio.Seq import Seq
from collections import Counter
import re
tree=Phylo.read('raw/hg38.470way.nh','newick')
names=Phylo.read('raw/hg38.470way.scientificNames.nh','newick')
assert all(a.branch_length==b.branch_length for a,b in zip(tree.find_clades(),names.find_clades(),strict=True))
taxa={a.name:b.name for a,b in zip(tree.get_terminals(),names.get_terminals())}
def stitch(r,prefix="maf_",track="multiz470way",mapping=None):
    parts=[]
    for k,a,b in blocks(r):
        pos=a
        for m in sorted(read(prefix+k)[track],key=lambda m:m['chromStart']):
            rows=[x.split() for x in m['mafBlock'].split(';') if x.startswith('s ')]
            _,src,start,size,strand,_,seq=rows[0]
            assert src=='hg38.'+r['chrom'] and strand=='+' and int(start)==m['chromStart']
            idx=[i for i,z in enumerate(seq) if z!='-']
            lo=max(a,int(start));hi=min(b,int(start)+int(size))
            assert lo==pos and hi>lo
            pos=hi
            left=idx[lo-int(start)] if lo==a else 0
            right=idx[hi-int(start)-1]+1 if hi==b else len(seq)
            seg={}
            def taxon(src):
                name=src.split('.')[0]
                return name if mapping is None else mapping.get('_'.join(name.split('_')[:2]))
            dupe=Counter(taxon(x[1]) for x in rows)
            for _,src,start,size,strand,_,seq in rows:
                sp=taxon(src)
                if sp not in taxa or dupe[sp]!=1:continue
                s=seq[left:right].upper()
                p=int(start)+len(seq[:left].replace('-',''))
                seg[sp]=(src,strand,p,p+len(s.replace('-','')),s)
            parts.append((k,seg))
        assert pos==b
    joined={}
    reasons=Counter()
    for sp in set.intersection(*(set(seg) for k,seg in parts)):
        last=None
        ss=[]
        for k,seg in parts:
            src,strand,x,y,s=seg[sp]
            if last:
                kk,sc,st,prev=last
                if src!=sc or st!=strand or x<prev or (kk==k and x!=prev):break
            last=k,src,strand,y
            ss.append(s)
        else:
            seq=''.join(ss)
            joined[sp]=seq if r['strand']=='+' else str(Seq(seq).reverse_complement())
            continue
        reasons['noncontiguous']+=1
    h=joined['hg38']
    assert h.replace('-','')==r['cds']
    assert all(len(t)==len(h) for t in joined.values())
    intact={}; relaxed={}; gapped={}
    seen=set()
    for sp in taxa:
        if sp not in joined:continue
        binomial='_'.join(taxa[sp].split('_')[:2])
        if binomial in seen:continue
        pairs=[(x,y) for x,y in zip(h,joined[sp]) if x!='-' or y!='-']
        ref=''.join(x for x,y in pairs)
        seq=''.join(y for x,y in pairs)
        if set(seq)-set('ACGT-'):reasons['ambiguity']+=1;continue
        if any(len(m)%3 for s in (ref,seq) for m in re.findall('-+',s)):
            reasons['frameshift']+=1;continue
        coding=seq.replace('-','')
        if not coding:continue
        seen.add(binomial)
        if '-' not in ref+seq:relaxed[sp]=seq
        if coding[:3]!='ATG' or coding[-3:] not in ('TAA','TGA','TAG') or '*' in str(Seq(coding[:-3]).translate()):
            reasons['ORF disrupted']+=1;continue
        if '-' in ref+seq:
            gapped[sp]=dict(reference=ref,aligned=seq)
            continue
        intact[sp]=seq
    return dict(full_length=intact,in_frame_indels=gapped,ungapped_all=relaxed,exclusions=dict(reasons),continuous_rows=len(joined))
if __name__=='__main__':
    dump('results/taxa.json',taxa)
    aln={}
    for r in selection():
        d=stitch(r)
        aln[r['id']]=d
        print(r['id'],r['gene'],d['continuous_rows'],len(d['ungapped_all']),len(d['full_length']),len(d['in_frame_indels']),len(set(d['full_length'].values())))
    dump('results/alignments.json',aln)
