from fetch import *
from Bio.SeqIO.FastaIO import SimpleFastaParser
import re,pyBigWig
from collections import Counter
top=selection()
def check():
    db=Path('raw/human.fa.gz')
    info=dict(url='https://rest.uniprot.org/uniprotkb/stream?format=fasta&includeIsoform=true&query=organism_id%3A9606&compressed=true',sha256=hashlib.sha256(db.read_bytes()).hexdigest())
    counts=Counter()
    hits={r['id']:[] for r in top}
    patt=re.compile('|'.join(r['aa'][1:] for r in top))
    with gzip.open(db,'rt') as infile:
        for name,seq in SimpleFastaParser(infile):
            assert 'OX=9606' in name
            counts[name[:2]]+=1
            if patt.search(seq):
                for r in top:
                    aa=r['aa']
                    if aa[1:] in seq:
                        hits[r['id']].append(dict(entry=name,exact=seq==aa,contains=aa in seq,position_after_met=seq.index(aa[1:])+1))
    dump('results/uniprot.json',dict(**info,counts=counts,hits=hits))
    print(counts,{k:v[:2] for k,v in hits.items() if v})
if __name__=='__main__':
    check()
    for name in ['openprot.kozak.bb','gencNcOrf.bb','MetamORF.kozak.bb','openprotMs.bb','unipSp.bb','unipAliTrembl.bb']:
        b=pyBigWig.open(str(orig/'data'/name))
        for r in top:
            if r['id'] in ['O21','O32','O39','O41','O42','O44','O46']:
                for k,a,z in blocks(r):
                    for s,e,t in (b.entries(r['chrom'],a,z) or [])[:3]:print(r['id'],name,s,e,t[:110])
