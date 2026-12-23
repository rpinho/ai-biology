from overlap import *
from extra import extras
import pyBigWig
def catalog(top):
    b=pyBigWig.open(str(orig/'data/openprot.kozak.bb'))
    out={}
    for r in top:
        hits={}
        for a,z in r['blocks']:
            for s,e,t in (b.entries(r['chrom'],a,z) or []):
                f=t.split('\t')
                sizes,starts=[list(map(int,f[i].strip(',').split(','))) for i in (7,8)]
                bl=[[s+x,s+x+l] for x,l in zip(starts,sizes)]
                if any(x<z and a<y for x,y in bl):
                    hits[f[0]]=dict(blocks=bl,strand=f[2],exact=bl==r['blocks'] and f[2]==r['strand'],raw=t)
        out[r['id']]=hits
    dump('results/openprot.json',out)
def control():
    r=next(x for x in json.load(open(source)) if x['gene']=='LINC02244' and x['blocks']==[[99361384,99361489]])
    for k,url in jobs([r]):
        if not k.startswith('epo_'):get((k,url))
    d=gate(r)
    assert any(x['relative']=='opposite' and x['kind']=='CDS' and x['source']=='Ensembl' and x['gene']=='LRRC28' for x in d['hits'])
    dump('results/control.json',dict(record=r,gate1=d))
def followup():
    yield 'cluhp3','https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=gene&id=100132341&retmode=json'
    for i in ['O21','O32','O39','O41','O42']:
        r=next(x for x in selection() if x['id']==i)
        s=r['aa']
        for db in ['pm','ep']:
            def group(vals):return '('+' OR '.join('"'+x+'"'+('[All Fields]' if db=='pm' else '') for x in dict.fromkeys(vals))+')'
            for tag,q in [('peptide',group([s,s[1:],s[:10],s[-10:],r['cds'],r['cds'][:-3]])),('stable',group([r['gene_id'].split('.')[0]]+[t.split('.')[0] for t in r['tx']]))]:
                if db=='pm':url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urlencode(dict(db='pubmed',retmode='json',retmax=500,term=q,tool='orf_literature_audit'))
                else:url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=q,format='json',pageSize=500,resultType='lite'))
                yield db+'_'+tag+'_'+i,url
    for pmid in ['40386228','37354922','41245993','37932451']:
        yield 'article_'+pmid,'https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query='EXT_ID:'+pmid+' AND SRC:MED',format='json',resultType='core'))
if __name__=='__main__':
    catalog(selection())
    control()
    with ThreadPoolExecutor(4) as pool:list(pool.map(get,followup()))
