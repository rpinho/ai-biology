from fetch import *
ids=set()
js={}
for r in selection():
    if not json.load(open('results/overlap.json'))[r['id']]['strict_pass']:continue
    for k,a,b in blocks(r):
        query=f'9606[Taxonomy ID] AND {r["chrom"][3:]}[Chromosome] AND {a-50000}:{b+50000}[CPOS]'
        job=('ncbi_window_'+k,'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urlencode(dict(db='gene',retmode='json',retmax=100,term=query)))
        get(job)
        hits=read(job[0])['esearchresult']
        assert not hits.get('errorlist',{}).get('fieldsnotfound') and 'CHRPOS' in hits['querytranslation']
        assert int(hits['count'])==len(hits['idlist'])
        print(k,hits['querytranslation'],hits['idlist'],hits.get('errorlist'))
        ids.update(hits['idlist'])
        js[k]=hits['idlist']
if ids:
    get(('gene_records','https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=gene&retmode=json&id='+','.join(sorted(ids))))
    data=read('gene_records')['result']
    for k,v in js.items():
        print(k,[(data[z]['name'],data[z]['description'],data[z]['genomicinfo']) for z in v if any(min(g['chrstart'],g['chrstop']) < int(k.split('-')[1]) and max(g['chrstart'],g['chrstop']) >= int(k.split(':')[1].split('-')[0])-1 for g in data[z]['genomicinfo'])])
