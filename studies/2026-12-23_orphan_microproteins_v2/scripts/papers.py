from fetch import *
import re,xml.etree.ElementTree as ET
def verify(i):
    r=next(x for x in selection() if x['id']==i)
    out=[]
    for d in read('ep_stable_'+i)['resultList']['result']:
        p=d['pmcid']
        fn=Path('raw/'+p+'.xml.gz')
        url='https://www.ebi.ac.uk/europepmc/webservices/rest/'+p+'/fullTextXML'
        row=dict(id=d['id'],title=d['title'],url=url)
        out.append(row)
        if not fn.exists():
            try:resp=requests.get(url,timeout=15)
            except requests.RequestException:
                row.update(status='timeout');continue
            if not resp.ok:
                row.update(status=resp.status_code);continue
            fn.write_bytes(gzip.compress(resp.content))
        s=' '.join(ET.fromstring(gzip.decompress(fn.read_bytes())).itertext())
        tokens=[x.split('.')[0] for x in [r['gene_id'],*r['tx'],r['gene']]]
        row['contexts']=[s[max(0,m.start()-60):m.end()+65] for m in re.finditer('|'.join(tokens),s,re.I)][:6]
        row['peptide_found']=r['aa'] in re.sub(r'\s+','',s).upper()
        print(i,p,row.get('contexts',[])[:1],row['peptide_found'])
    return out
with ThreadPoolExecutor(3) as pool:
    ids=['O21','O39','O32','O41','O42']
    dump('results/papers.json',dict(zip(ids,pool.map(verify,ids))))
