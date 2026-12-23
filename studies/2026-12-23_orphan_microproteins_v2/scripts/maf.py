from fetch import *
jj={'maf_'+k[4:]:v.replace('ncbiRefSeq','multiz470way') for k,v in jobs(json.loads(Path('results/top50.json').read_text())) if k.startswith('ref_')}
with ThreadPoolExecutor(3) as pool:list(pool.map(get,jj.items()))
print('missing',[k for k in jj if not path(k).exists()])
