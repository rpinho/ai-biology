from fetch import *
from Bio.Seq import Seq
import collections
def gate(r):
    seq=''
    hits=[]
    genes={}
    for k,a,b in blocks(r):
        def hit(x,y):return x<b and a<y
        def record(source,kind,name,t,strand,x,y):
            hits.append(dict(block=k,source=source,kind=kind,gene=name,id=t,strand=strand,relative='same' if strand==r['strand'] else 'opposite',start0=x,end0=y))
        dna=read('dna_'+k)
        assert dna['genome']=='hg38' and dna['chrom']==r['chrom'] and (a,b)==(dna['start'],dna['end'])
        seq+=dna['dna'].upper()
        features=read('overlap_'+k)
        assert all(f['assembly_name']=='GRCh38' and f['seq_region_name']==r['chrom'][3:] for f in features)
        gmap={f['id']:f for f in features if f['feature_type']=='gene'}
        genes.update(gmap)
        tx={f['id']:f for f in features if f['feature_type']=='transcript'}
        cds=defaultdict(list)
        for f in features:
            if f['feature_type']=='cds':cds[f['Parent']].append((f['start']-1,f['end']))
        for f in features:
            x,y=f['start']-1,f['end']
            if not hit(x,y):continue
            ty=f['feature_type']
            p=f.get('Parent')
            feat=tx.get(p,{})
            gene=gmap.get(feat.get('Parent'),{}) if ty in ('exon','cds') else gmap.get(p,{}) if ty=='transcript' else f
            nm=gene.get('external_name',gene.get('id',p))
            strand='+' if f['strand']==1 else '-'
            kind=None
            if ty in ('gene','transcript') and 'pseudogene' in (f['biotype']+' '+(f.get('description') or '')).lower():kind='pseudogene'
            if ty=='cds':kind='CDS'
            if ty=='exon':
                if any(s<y and x<e for s,e in cds[p]) or f.get('ensembl_phase',-1) in (0,1,2) or f.get('ensembl_end_phase',-1) in (0,1,2):kind='CDS-bearing exon'
                elif cds[p] or feat.get('biotype','').startswith('protein_coding'):kind='UTR exon'
                elif gene.get('biotype','').startswith('protein_coding'):kind='other coding-gene exon'
            if kind:record('Ensembl',kind,nm,p if ty in ('exon','cds') else f['id'],strand,x,y)
        ref=read('ref_'+k)
        assert ref['genome']=='hg38' and ref['chrom']==r['chrom'] and (a,b)==(ref['start'],ref['end'])
        for f in (ref.get('ncbiRefSeq') or []):
            lo,hi=f['cdsStart'],f['cdsEnd']
            if hi<=lo:continue
            for x,y in zip(*[map(int,f[n].strip(',').split(',')) for n in ('exonStarts','exonEnds')]):
                if not hit(x,y):continue
                def add(kind,x,y):record('RefSeq',kind,f['name2'],f['name'],f['strand'],x,y)
                if x<hi and lo<y:
                    add('CDS-bearing exon',x,y)
                    if hit(max(x,lo),min(y,hi)):add('CDS',max(x,lo),min(y,hi))
                else:add('UTR exon',x,y)
    if r['strand']=='-':seq=str(Seq(seq).reverse_complement())
    assert seq==r['cds'] and str(Seq(seq).translate())==r['aa']+'*'
    reasons=sorted(set(h['kind'] for h in hits))
    return dict(ucsc_translation_verified=True,strict_pass=not hits,cds_exon_pass=not any(h['kind'] in ['CDS','pseudogene','CDS-bearing exon'] or h['relative']=='opposite' for h in hits),reasons=reasons,hits=hits,genes=list(genes.values()))
if __name__=='__main__':
    results={}
    for r in selection():
        try:d=gate(r)
        except FileNotFoundError as e: print(e);continue
        results[r['id']]=d
        print(r['id'],r['gene'],d['strict_pass'],d['cds_exon_pass'],d['reasons'],set((h['gene'],h['relative']) for h in d['hits'] if h['relative']=='opposite' or h['kind'] in ('CDS','pseudogene')))
    dump('results/overlap.json',results)
