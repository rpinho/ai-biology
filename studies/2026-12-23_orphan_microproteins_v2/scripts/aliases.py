from fetch import *
def old():
    for i,names in [('O21',['RP11-449H11.1','LCMT1-AS1','ENST00000563962']),('O39',['CLUHP3','C16orf67','ENST00000562354','KIAA0664P3','KIAA0664L3'])]:
        for db in ['pm','ep']:
            def grp(vals):return '('+' OR '.join('"'+x+'"'+('[All Fields]' if db=='pm' else '') for x in vals)+')'
            q=grp(names)+' AND '+grp(['micropeptide','microprotein','small ORF','sORF','smORF','peptide','polypeptide','short open reading frame','ribosome profiling','translation product','alternative ORF','translated ORF','small protein','Ribo-seq','proteogenomics'])
            if db=='pm':url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urlencode(dict(db='pubmed',retmode='json',retmax=500,term=q,tool='orf_literature_audit'))
            else:url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=q,format='json',pageSize=500,resultType='lite'))
            yield db+'_legacy_'+i,url
for k,u in old():
    get((k,u))
    d=read(k)
    print(k,d.get('hitCount'),[(x['id'],x['title'][:52]) for x in d.get('resultList',{}).get('result',[])][:12],d.get('esearchresult',{}).get('count'))
