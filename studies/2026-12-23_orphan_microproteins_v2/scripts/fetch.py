import json, time, threading, requests, hashlib, gzip, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlencode
from collections import defaultdict

orig=Path('os.environ.get('ORPHAN_MICROPROTEINS_ORIG', '.')')
source=orig/'work/orfs_pccr.json'
def dump(f,x):
    Path(f).write_text(json.dumps(x,indent=2)+'\n')
def selection():
    data=json.loads(source.read_text())
    pool=[r for r in data if not r['fails'] and r['loc']!='overlap' and r['naa']<100]
    assert (len(data),len(pool))==(3387,915)
    pool.sort(key=lambda x:(-x['psi'],x['rank'],x['chrom'],x['blocks'],x['strand']))
    top=[dict(id=f'O{i:02}',**r) for i,r in enumerate(pool[:50],1)]
    assert len({r['aa'] for r in top})==50
    dump('results/top50.json',top)
    dump('results/source.json',dict(path=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),raw=len(data),eligible=len(pool),first_excluded=pool[50]))
    return top
def path(key):return Path('raw')/(key+'.json.gz')
def read(key):return json.loads(gzip.decompress(path(key).read_bytes()))['data']
def blocks(r):
    for a,b in r['blocks']:
        yield f"{r['chrom'][3:]}:{a+1}-{b}",a,b
lock=defaultdict(threading.Lock)
last=defaultdict(float)
local=threading.local()
def get(job):
    key,url=job
    if path(key).exists():return
    host=url.split('/')[2]
    delay={'eutils.ncbi.nlm.nih.gov':.39,'api.genome.ucsc.edu':.5,'www.ebi.ac.uk':.22}.get(host,.16)
    if not hasattr(local,'s'):local.s=requests.Session()
    for i in range(5):
        try:
            with lock[host]:
                time.sleep(max(0,last[host]+delay-time.time()))
                last[host]=time.time()
            resp=local.s.get(url,timeout=65)
            if key.startswith('epo_') and resp.status_code==400 and 'no alignment available' in resp.text:
                path(key).write_bytes(gzip.compress(json.dumps(dict(url=resp.url,utc=datetime.now(timezone.utc).isoformat(),status=resp.status_code,data=resp.json())).encode()))
                return
            resp.raise_for_status()
            d=resp.json()
            if isinstance(d,dict) and ('error' in d or 'ERROR' in d or 'ERROR' in d.get('esearchresult',{})):raise ValueError(str(d)[:220])
            path(key).write_bytes(gzip.compress(json.dumps(dict(url=resp.url,utc=datetime.now(timezone.utc).isoformat(),status=resp.status_code,data=d)).encode()))
            print('ok',key,flush=True)
            return
        except Exception as e:
            print('retry',key,str(e)[:180],flush=True)
            time.sleep(2**i+1)
    print('FAILED',key,flush=True)
def jobs(top):
    ens='https://rest.ensembl.org/'
    yield 'release',ens+'info/data?content-type=application/json'
    for r in top:
        for k,a,b in blocks(r):
            yield 'overlap_'+k,ens+'overlap/region/human/'+k+'?feature=gene;feature=transcript;feature=exon;feature=cds;content-type=application/json'
            yield 'epo_'+k,ens+'alignment/region/human/'+k+'?method=EPO_EXTENDED;species_set_group=mammals;content-type=application/json'
            u='https://api.genome.ucsc.edu/getData/'
            region=f"genome=hg38;chrom={r['chrom']};start={a};end={b}"
            yield 'dna_'+k,u+'sequence?'+region
            yield 'ref_'+k,u+'track?track=ncbiRefSeq;'+region
def lit(top):
    for r in top:
        names=list(dict.fromkeys([r['gene'],r['gene_id'].split('.')[0]]+[t.split('.')[0] for t in r['tx'][:4]]))
        words=['microprotein','micropeptide','sORF','smORF','uORF','dORF','small open reading frame','upstream open reading frame','downstream open reading frame','alternative ORF','small ORF','noncanonical ORF','microproteins','micropeptides','uORFs','altORF','miniprotein','short open reading frame']
        for db in ['pm','ep']:
            def term(s):return '"'+s+'"'+('[All Fields]' if db=='pm' else '')
            def group(ss):return '('+' OR '.join(map(term,ss))+')'
            for tag,q in [('seq',term(r['aa'])),('host',group(names)+' AND '+group(words))]:
                if db=='pm':
                    url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urlencode(dict(db='pubmed',retmode='json',retmax=500,term=q,tool='orf_literature_audit'))
                else:
                    url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=q,format='json',pageSize=500,resultType='lite'))
                yield db+'_'+tag+'_'+r['id'],url
if __name__=='__main__':
    top=selection()
    jj=dict((lit if 'lit' in sys.argv else jobs)(top))
    with ThreadPoolExecutor(6) as pool:list(pool.map(get,jj.items()))
    print('missing',[k for k in jj if not path(k).exists()])
