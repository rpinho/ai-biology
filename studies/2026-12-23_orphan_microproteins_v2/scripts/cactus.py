from model import *
mapping={'hg38':'hg38'}
for k,v in taxa.items():mapping.setdefault('_'.join(v.split('_')[:2]),k)
def fetch447():
    for k,url in jobs(selection()):
        if k.startswith('ref_'):yield 'cactus_'+k[4:],url.replace('ncbiRefSeq','cactus447way')
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:list(pool.map(get,dict(fetch447()).items()))
    results={}
    for r in selection():
        i=r['id']
        d=stitch(r,'cactus_','cactus447way',mapping)
        seq=project(d)
        f=fit(seq)
        print(i,f['n'],f.get('omega'),f.get('p'),flush=True)
        results[i]=dict(intact=f,sequences=seq)
    dump('results/cactus.json',results)
