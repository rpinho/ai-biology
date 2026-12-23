from fetch import *
extras={'O21':['LINC02175','LCMT1 antisense RNA 1'],'O32':['LOC105375921','XR_001745976','IP_571482','IP571482','ZBTB10-AS1'],'O39':['CLUHP3','C16orf67','KIAA0664L3','KIAA0664P3','URLC3','IP_725120','ENSG00000261731'],'O41':['SALM2','IP_2273088','ORF1163850'],'O42':['SALM2'],'O44':['ZNF803'],'O46':['LOC124903446','XR_007064532']}
def ej():
    for r in selection():
        i=r['id']
        if i not in extras:continue
        q=r['aa']
        names=extras[i]+[r['gene'],r['gene_id'].split('.')[0]]+[t.split('.')[0] for t in r['tx']]
        probes=list(dict.fromkeys([q[1:],q[:12],q[-12:],r['cds']]+[str(x) for a,b in r['blocks'] for x in [a,a+1,b]]))
        terms=['microprotein','micropeptide','smORF','uORF','sORF','altORF','upstream ORF','small ORF','small open reading frame','noncanonical translation','peptide encoded','short peptide','small peptide','encoded peptide','miniprotein','alternative protein','noncanonical peptide','cryptic peptide','nascent peptide','microproteins','micropeptides','uORFs','upstream open reading frames','non-canonical ORF']
        for db in ['pm','ep']:
            def gr(ss):return '('+' OR '.join('"'+s+'"'+('[All Fields]' if db=='pm' else '') for s in ss)+')'
            queries={'probe':gr(probes),'alias':gr(names)+' AND '+gr(terms)}
            if i in ('O21','O32','O39','O46'):
                queries['ids']=gr(names if i!='O39' else [x for x in names if x not in ['C16orf67','URLC3']])
            for tag,q in queries.items():
                if db=='pm':url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urlencode(dict(db='pubmed',retmode='json',retmax=500,term=q,tool='orf_literature_audit'))
                else:url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=q,format='json',pageSize=500,resultType='lite'))
                yield db+'_'+tag+'_'+i,url
    for r in selection():
        if not json.load(open('results/overlap.json'))[r['id']]['cds_exon_pass']:continue
        for k,a,b in blocks(r):
            for track in ['ncbiRefSeqOther','wgEncodeGencodePseudoGeneV50']:
                yield track+'_'+k,f"https://api.genome.ucsc.edu/getData/track?track={track};genome=hg38;chrom={r['chrom']};start={a};end={b}"
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:list(pool.map(get,dict(ej()).items()))
