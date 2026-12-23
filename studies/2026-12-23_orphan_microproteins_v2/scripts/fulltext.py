from fetch import *
import re,xml.etree.ElementTree as ET
def audit(d):
    p=d.get('pmcid')
    row=dict(id=d['id'],title=d['title'],pmcid=p)
    if p:
        url='https://www.ebi.ac.uk/europepmc/webservices/rest/'+p+'/fullTextXML'
        row['url']=url
        fn=Path('raw/'+p+'.xml.gz')
        for suffix in ['', '?format=xml']:
            if fn.exists():break
            try:
                resp=requests.get(url+suffix,timeout=12)
                if resp.ok:
                    ET.fromstring(resp.content)
                    fn.write_bytes(gzip.compress(resp.content))
            except (requests.RequestException,ET.ParseError):continue
        if fn.exists():
            row['scope']='PMC article XML'
            s=' '.join(ET.fromstring(gzip.decompress(fn.read_bytes())).itertext())
    if 'scope' not in row:
        key='article_'+d['id']
        get((key,'https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query='EXT_ID:'+d['id']+' AND SRC:'+d['source'],format='json',resultType='core'))))
        res=read(key)['resultList']['result']
        s=res[0].get('abstractText','') if res else ''
        row['scope']='abstract' if s else 'title only'
    row['contexts']=[s[max(0,m.start()-45):m.end()+45] for m in re.finditer('LCMT1-AS1|RP11-449H11.1|ENSG00000260448|ENST00000563962|LINC02175',s,re.I)][:3]
    row['contains_peptide']=('MIVMRKLHSIK' in re.sub(r'\s+','',s).upper())
    print(d['id'],row['scope'],len(row['contexts']),row['contains_peptide'],flush=True)
    return row
with ThreadPoolExecutor(3) as pool:
    dump('results/O21_literature.json',list(pool.map(audit,read('ep_ids_O21')['resultList']['result'])))
